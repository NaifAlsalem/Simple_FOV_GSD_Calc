"""Quick FOV, swath and GSD calculator for a nadir-pointing sensor."""
import argparse
import math

from leo_optics import geometry


def main():
    parser = argparse.ArgumentParser(
        description="Compute FOV, swath and GSD for a nadir-pointing sensor.")
    parser.add_argument("sensor_width", type=float, help="Sensor width (mm)")
    parser.add_argument("focal_length", type=float, help="Focal length (mm)")
    parser.add_argument("altitude", type=float, help="Altitude above ground (m)")
    pixel = parser.add_mutually_exclusive_group()
    pixel.add_argument("--pixels", type=int, help="Pixels across the sensor width")
    pixel.add_argument("--pitch-um", type=float, help="Pixel pitch (um)")
    args = parser.parse_args()
    for name, value in vars(args).items():
        if value is not None and value <= 0:
            parser.error(f"{name} must be positive")

    fov = geometry.field_of_view(args.sensor_width, args.focal_length)
    print(f"FOV: {math.degrees(fov):.2f} degrees")
    try:
        print(f"Swath: {geometry.swath(args.altitude, fov):.2f} m")
    except ValueError as error:
        parser.error(str(error))

    if args.pixels:
        pitch_mm = args.sensor_width / args.pixels
    elif args.pitch_um:
        pitch_mm = args.pitch_um / 1000
    else:
        print("GSD: add --pixels or --pitch-um to compute it")
        return
    gsd = geometry.gsd_nadir(args.altitude, pitch_mm, args.focal_length)
    print(f"GSD: {gsd:.4g} m per pixel")


if __name__ == "__main__":
    main()
