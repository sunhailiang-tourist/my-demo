import Foundation
import Vision
import AppKit

let path = CommandLine.arguments[1]
guard let img = NSImage(contentsOfFile: path),
      let tiff = img.tiffRepresentation,
      let bmp = NSBitmapImageRep(data: tiff),
      let cg = bmp.cgImage else {
    fputs("cannot load \(path)\n", stderr)
    exit(1)
}
let req = VNRecognizeTextRequest()
req.recognitionLanguages = ["zh-Hans", "en-US"]
req.recognitionLevel = .accurate
req.usesLanguageCorrection = false
let handler = VNImageRequestHandler(cgImage: cg, options: [:])
try handler.perform([req])
let obs = req.results ?? []
for o in obs {
    if let c = o.topCandidates(1).first {
        let r = o.boundingBox
        print(String(format: "%.3f,%.3f,%.3f,%.3f|%@", r.minX, r.minY, r.width, r.height, c.string))
    }
}
