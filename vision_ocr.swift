import Foundation
import Vision
import ImageIO

// A standalone, local-only OCR helper. Compile once with swiftc.
guard CommandLine.arguments.count == 3 else {
    FileHandle.standardError.write(Data("Usage: vision-ocr IMAGE LANGUAGES\n".utf8))
    exit(2)
}
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = true
request.recognitionLanguages = CommandLine.arguments[2].split(separator: ",").map(String.init)
do {
    let handler = VNImageRequestHandler(url: url, options: [:])
    try handler.perform([request])
    for observation in request.results ?? [] {
        if let candidate = observation.topCandidates(1).first { print(candidate.string) }
    }
} catch {
    FileHandle.standardError.write(Data("Vision OCR failed: \(error)\n".utf8))
    exit(1)
}
