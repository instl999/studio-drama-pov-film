// Where the people are in a take: every body macOS Vision's pose detector finds at the given times of a video, as its height,
// centre x and centre y (fractions of the frame, y from the top) and how many of its joints it is sure of. A pose, not a
// person rectangle: on film C's S08 the rectangle lost the supervisor side-on for a second while her pose held. The frame
// reading follows ~/lan/short-drama's framing.swift. Built and run by series/tools/positions.py.
//
//   positions VIDEO T1 [T2 ...]     prints, per time: T <tab> h,cx,cy,joints,head joints,shoulder width;... <tab> face h,face cx;...
// (a face's height says how near someone is whichever way they turn; a back has none, and then the shoulders do)
// (a body with no head joint is most often my own arm and hand at the bottom of the frame)
import AVFoundation
import Foundation
import Vision

let args = CommandLine.arguments
if args.count < 3 {
    FileHandle.standardError.write("usage: positions VIDEO T1 [T2 ...]\n".data(using: .utf8)!)
    exit(2)
}
let gen = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: args[1])))
gen.requestedTimeToleranceBefore = .zero
gen.requestedTimeToleranceAfter = .zero
gen.appliesPreferredTrackTransform = true
for t in args[2...].compactMap({ Double($0) }) {
    let sema = DispatchSemaphore(value: 0)
    var image: CGImage?
    Task {
        image = try? await gen.image(at: CMTime(seconds: t, preferredTimescale: 600)).image
        sema.signal()
    }
    sema.wait()
    guard let img = image else { print(String(format: "%.3f\t", t)); continue }
    let req = VNDetectHumanBodyPoseRequest()
    let faceReq = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req, faceReq])
    let faces = (faceReq.results ?? []).map { String(format: "%.4f,%.4f", $0.boundingBox.height, $0.boundingBox.midX) }
    let rows = (req.results ?? []).compactMap { o -> String? in
        guard let pts = try? o.recognizedPoints(.all) else { return nil }
        let ok = pts.values.filter { $0.confidence > 0.3 }
        if ok.count < 4 { return nil }
        let xs = ok.map { $0.location.x }, ys = ok.map { $0.location.y }
        let head: [VNHumanBodyPoseObservation.JointName] = [.nose, .neck, .leftEye, .rightEye, .leftEar, .rightEar]
        let heads = head.filter { (pts[$0]?.confidence ?? 0) > 0.3 }.count
        var shoulders = 0.0                         // shoulder width: how near they are (a height mixes up near and full-length)
        if let l = pts[.leftShoulder], let r = pts[.rightShoulder], l.confidence > 0.3, r.confidence > 0.3 {
            shoulders = hypot(l.location.x - r.location.x, l.location.y - r.location.y)
        }
        return String(format: "%.4f,%.4f,%.4f,%d,%d,%.4f", ys.max()! - ys.min()!, xs.reduce(0, +) / Double(xs.count),
                      1 - (ys.max()! + ys.min()!) / 2, ok.count, heads, shoulders)
    }
    print(String(format: "%.3f", t) + "\t" + rows.joined(separator: ";") + "\t" + faces.joined(separator: ";"))
}
