// Lifts the figure off its background with the Mac's own subject finder (Vision, macOS 14 or later). swift cutout.swift in.png out.png
import AppKit; import Vision; import CoreImage
let a = CommandLine.arguments, img = CIImage(contentsOf: URL(fileURLWithPath: a[1]))!, h = VNImageRequestHandler(ciImage: img), q = VNGenerateForegroundInstanceMaskRequest()
try h.perform([q]); guard let r = q.results?.first else { print("no subject found"); exit(3) }
let m = CIImage(cvPixelBuffer: try r.generateScaledMaskForImage(forInstances: r.allInstances, from: h))
let f = CIFilter(name: "CIBlendWithMask", parameters: [kCIInputImageKey: img, kCIInputMaskImageKey: m, kCIInputBackgroundImageKey: CIImage(color: .clear).cropped(to: img.extent)])!.outputImage!
let c = CIContext(); try c.writePNGRepresentation(of: f, to: URL(fileURLWithPath: a[2]), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!); print("subjects", r.allInstances.count)
