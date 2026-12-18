import Foundation
import Vision
import AppKit

struct LineItem {
    let minX: CGFloat
    let midY: CGFloat
    let text: String
}

func ocrImage(at url: URL) -> String {
    guard let image = NSImage(contentsOf: url),
          let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        return ""
    }

    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["zh-Hans", "en-US"]
    request.usesLanguageCorrection = true

    let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    do {
        try handler.perform([request])
    } catch {
        fputs("OCR error on \(url.lastPathComponent): \(error)\n", stderr)
        return ""
    }

    guard let observations = request.results else {
        return ""
    }

    var items: [LineItem] = []
    for obs in observations {
        guard let top = obs.topCandidates(1).first else { continue }
        let box = obs.boundingBox
        // Vision boundingBox origin is bottom-left; midY increases upward.
        items.append(LineItem(minX: box.minX, midY: box.midY, text: top.string))
    }

    // Sort descending by midY (top to bottom)
    items.sort { $0.midY > $1.midY }

    // Group into lines where midY differs by <= 0.010
    var lines: [[LineItem]] = []
    for item in items {
        if var lastLine = lines.last, let refY = lastLine.first?.midY, abs(refY - item.midY) <= 0.010 {
            lastLine.append(item)
            lines[lines.count - 1] = lastLine
        } else {
            lines.append([item])
        }
    }

    // Within each line sort ascending by minX (left to right)
    let outputLines = lines.map { line -> String in
        let sorted = line.sorted { $0.minX < $1.minX }
        return sorted.map { $0.text }.joined(separator: " ")
    }

    return outputLines.joined(separator: "\n")
}

let args = CommandLine.arguments
guard args.count >= 3 else {
    fputs("Usage: vision_ocr <input_dir> <output_json>\n", stderr)
    exit(1)
}

let inputDir = URL(fileURLWithPath: args[1])
let outputJson = URL(fileURLWithPath: args[2])

let fm = FileManager.default
let files = try fm.contentsOfDirectory(at: inputDir, includingPropertiesForKeys: nil)
    .filter { ["jpg", "jpeg", "png", "webp", "tif", "tiff"].contains($0.pathExtension.lowercased()) }
    .sorted { $0.lastPathComponent < $1.lastPathComponent }

let total = files.count
fputs("Starting Vision OCR on \(total) images...\n", stderr)

var results = Array(repeating: "", count: total)
let lock = NSLock()
let semaphore = DispatchSemaphore(value: 6)
let group = DispatchGroup()
var completed = 0

for (idx, fileURL) in files.enumerated() {
    group.enter()
    semaphore.wait()
    DispatchQueue.global(qos: .userInitiated).async {
        autoreleasepool {
            let text = ocrImage(at: fileURL)
            lock.lock()
            results[idx] = text
            completed += 1
            if completed % 25 == 0 || completed == total {
                fputs("OCR progress: \(completed)/\(total)\n", stderr)
            }
            lock.unlock()
        }
        semaphore.signal()
        group.leave()
    }
}

group.wait()

var pageRecords: [[String: Any]] = []
for (idx, fileURL) in files.enumerated() {
    pageRecords.append([
        "page": idx + 1,
        "filename": fileURL.lastPathComponent,
        "text": results[idx]
    ])
}

let jsonData = try JSONSerialization.data(withJSONObject: pageRecords, options: [.prettyPrinted])
try jsonData.write(to: outputJson)
fputs("Saved OCR JSON to \(outputJson.path)\n", stderr)
