"""Generate a Kobuki robot_description augmented with a simulated ZED 2i camera."""

from __future__ import annotations

import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from typing import Iterable


def _run_xacro(xacro_path: str, xacro_args: Iterable[str]) -> str:
    command = ["xacro", "--inorder", xacro_path, *xacro_args]
    try:
        result = subprocess.run(
            command,
            check=True,
            text=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as exc:  # pragma: no cover - CLI helper
        sys.stderr.write(exc.stderr)
        raise

    return result.stdout


def _ensure_unique(root: ET.Element, tag: str, name: str) -> None:
    if root.find(f"./{tag}[@name='{name}']") is not None:
        raise RuntimeError(f"{tag} '{name}' already exists in robot_description")


def _add_camera_links(
    robot: ET.Element,
    parent_link: str,
    camera_link: str,
    optical_link: str,
    xyz: tuple[float, float, float],
) -> None:
    _ensure_unique(robot, "link", camera_link)
    _ensure_unique(robot, "link", optical_link)
    _ensure_unique(robot, "joint", f"{camera_link}_joint")
    _ensure_unique(robot, "joint", f"{optical_link}_joint")

    def _add_box(link: ET.Element) -> None:
        visual = ET.SubElement(link, "visual")
        ET.SubElement(visual, "origin", attrib={"xyz": "0 0 0", "rpy": "0 0 0"})
        geometry = ET.SubElement(visual, "geometry")
        ET.SubElement(geometry, "box", attrib={"size": "0.05 0.05 0.05"})

        collision = ET.SubElement(link, "collision")
        ET.SubElement(collision, "origin", attrib={"xyz": "0 0 0", "rpy": "0 0 0"})
        c_geometry = ET.SubElement(collision, "geometry")
        ET.SubElement(c_geometry, "box", attrib={"size": "0.05 0.05 0.05"})

    camera = ET.SubElement(robot, "link", attrib={"name": camera_link})
    _add_box(camera)
    inertial = ET.SubElement(camera, "inertial")
    ET.SubElement(inertial, "origin", attrib={"xyz": "0 0 0", "rpy": "0 0 0"})
    ET.SubElement(inertial, "mass", attrib={"value": "0.1"})
    inertia = ET.SubElement(inertial, "inertia")
    inertia.attrib.update(
        {"ixx": "1e-4", "ixy": "0", "ixz": "0", "iyy": "1e-4", "iyz": "0", "izz": "1e-4"}
    )

    optical = ET.SubElement(robot, "link", attrib={"name": optical_link})
    _add_box(optical)
    optical_inertial = ET.SubElement(optical, "inertial")
    ET.SubElement(optical_inertial, "origin", attrib={"xyz": "0 0 0", "rpy": "0 0 0"})
    ET.SubElement(optical_inertial, "mass", attrib={"value": "0.001"})
    optical_inertia = ET.SubElement(optical_inertial, "inertia")
    optical_inertia.attrib.update(
        {"ixx": "1e-6", "ixy": "0", "ixz": "0", "iyy": "1e-6", "iyz": "0", "izz": "1e-6"}
    )

    camera_joint = ET.SubElement(
        robot,
        "joint",
        attrib={"name": f"{camera_link}_joint", "type": "fixed"},
    )
    ET.SubElement(camera_joint, "parent", attrib={"link": parent_link})
    ET.SubElement(camera_joint, "child", attrib={"link": camera_link})
    ET.SubElement(
        camera_joint,
        "origin",
        attrib={"xyz": f"{xyz[0]} {xyz[1]} {xyz[2]}", "rpy": "0 0 0"},
    )

    optical_joint = ET.SubElement(
        robot,
        "joint",
        attrib={"name": f"{optical_link}_joint", "type": "fixed"},
    )
    ET.SubElement(optical_joint, "parent", attrib={"link": camera_link})
    ET.SubElement(optical_joint, "child", attrib={"link": optical_link})
    ET.SubElement(
        optical_joint,
        "origin",
        attrib={"xyz": "0 0 0", "rpy": "0 0 0"},
    )


def _add_camera_sensor(
    robot: ET.Element,
    optical_link: str,
    update_rate: float,
    width: int,
    height: int,
    horizontal_fov: float,
    image_topic: str,
    camera_info_topic: str,
    frame_name: str,
) -> None:
    gazebo = ET.SubElement(robot, "gazebo", attrib={"reference": optical_link})
    sensor = ET.SubElement(
        gazebo,
        "sensor",
        attrib={"name": "zed2i_right_camera", "type": "camera"},
    )
    ET.SubElement(sensor, "update_rate").text = str(update_rate)
    ET.SubElement(sensor, "pose").text = "0 0 0 0 0 0"

    camera = ET.SubElement(sensor, "camera")
    ET.SubElement(camera, "horizontal_fov").text = str(horizontal_fov)
    image = ET.SubElement(camera, "image")
    ET.SubElement(image, "width").text = str(width)
    ET.SubElement(image, "height").text = str(height)
    ET.SubElement(image, "format").text = "R8G8B8"
    clip = ET.SubElement(camera, "clip")
    ET.SubElement(clip, "near").text = "0.1"
    ET.SubElement(clip, "far").text = "40.0"

    plugin = ET.SubElement(
        sensor,
        "plugin",
        attrib={
            "name": "zed2i_right_camera_controller",
            "filename": "libgazebo_ros_camera.so",
        },
    )
    ros = ET.SubElement(plugin, "ros")
    ET.SubElement(ros, "namespace").text = ""
    # Map both image and image_raw to the chosen topic so downstream nodes see a single name.
    ET.SubElement(ros, "remapping").text = f"image:={image_topic}"
    ET.SubElement(ros, "remapping").text = f"image_raw:={image_topic}"
    ET.SubElement(ros, "remapping").text = f"camera_info:={camera_info_topic}"

    ET.SubElement(plugin, "frame_name").text = frame_name


def build_description(args: argparse.Namespace) -> str:
    base_urdf = _run_xacro(args.xacro_path, args.xacro_arg)
    robot = ET.fromstring(base_urdf)

    if robot.tag != "robot":
        raise RuntimeError("Expected root element 'robot' in xacro output")

    camera_link = args.camera_link
    optical_link = args.camera_optical_link
    _add_camera_links(
        robot,
        args.parent_link,
        camera_link,
        optical_link,
        (args.offset_x, args.offset_y, args.offset_z),
    )
    _add_camera_sensor(
        robot,
        optical_link,
        args.update_rate,
        args.image_width,
        args.image_height,
        args.horizontal_fov,
        args.image_topic,
        args.camera_info_topic,
        args.camera_optical_frame,
    )

    return ET.tostring(robot, encoding="unicode")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inject a ZED 2i right camera into the Kobuki urdf"
    )
    parser.add_argument("--xacro-path", required=True)
    parser.add_argument(
        "--xacro-arg",
        action="append",
        default=[],
        help="Extra argument to forward to xacro (e.g. foo:=bar)",
    )
    parser.add_argument("--parent-link", default="base_link")
    parser.add_argument("--camera-link", default="zed2i_right_camera_link")
    parser.add_argument(
        "--camera-optical-link", default="zed2i_right_camera_optical_frame"
    )
    parser.add_argument("--offset-x", type=float, default=0.12)
    parser.add_argument("--offset-y", type=float, default=-0.06)
    parser.add_argument("--offset-z", type=float, default=0.10)
    parser.add_argument("--update-rate", type=float, default=30.0)
    parser.add_argument("--image-width", type=int, default=1920)
    parser.add_argument("--image-height", type=int, default=1080)
    parser.add_argument("--horizontal-fov", type=float, default=1.396)
    parser.add_argument("--image-topic", default="/zed2i_right_camera/image_raw")
    parser.add_argument("--camera-info-topic", default="/zed2i_right_camera/camera_info")
    parser.add_argument(
        "--camera-optical-frame",
        default="zed2i_right_camera_optical_frame",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    robot_description = build_description(args)
    sys.stdout.write(robot_description)


if __name__ == "__main__":
    main()
