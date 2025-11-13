#!/usr/bin/env python3
"""Create a Gazebo world populated with deterministic blue/yellow cone layouts."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path
from textwrap import dedent
from typing import Iterable, List, Tuple


_RGBA_BY_COLOR = {
    "yellow": "1.0 0.8 0.1 1.0",
    "blue": "0.2 0.4 1.0 1.0",
    "orange": "1.0 0.5 0.0 1.0",
}


def _cone_model(name: str, color: str, pose: Tuple[float, float, float]) -> str:
    rgba = _RGBA_BY_COLOR[color]

    x, y, yaw = pose
    mesh_uri = "model://construction_cone/meshes/construction_cone.dae"
    return dedent(
        f"""
        <model name="{name}">
          <static>true</static>
          <pose>{x:.3f} {y:.3f} 0.0 0 0 {yaw:.3f}</pose>
          <link name="body">
            <collision name="collision">
              <geometry>
                <mesh><uri>{mesh_uri}</uri></mesh>
              </geometry>
            </collision>
            <visual name="visual">
              <geometry>
                <mesh><uri>{mesh_uri}</uri></mesh>
              </geometry>
              <material>
                <ambient>{rgba}</ambient>
                <diffuse>{rgba}</diffuse>
                <specular>0.1 0.1 0.1 1</specular>
              </material>
            </visual>
          </link>
        </model>
        """
    ).strip()


def _generate_centerline(
    pairs: int,
    spacing: float,
    rng: random.Random,
) -> List[Tuple[float, float]]:
    if pairs < 3:
        raise ValueError("pairs must be >= 3 to form a closed loop.")

    circumference = pairs * spacing
    base_radius = max(circumference / (2 * math.pi), spacing)

    harmonics = [
        (rng.uniform(0.05, 0.35), rng.uniform(0, 2 * math.pi), rng.randint(1, 4))
        for _ in range(3)
    ]

    points: List[Tuple[float, float]] = []
    for idx in range(pairs):
        angle = 2 * math.pi * idx / pairs
        radial_scale = 1.0
        for amp, phase, freq in harmonics:
            radial_scale += amp * math.sin(freq * angle + phase)
        radial_scale = max(0.3, radial_scale)
        radius = base_radius * radial_scale
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        points.append((x, y))

    return points


def _generate_layout(
    pairs: int,
    spacing: float,
    width: float,
    lateral_jitter: float,
    rng: random.Random,
) -> List[Tuple[str, float, float, float]]:
    cones: List[Tuple[str, float, float, float]] = []
    centerline = _generate_centerline(pairs, spacing, rng)

    for idx, (cx, cy) in enumerate(centerline):
        next_point = centerline[(idx + 1) % len(centerline)]
        heading = math.atan2(next_point[1] - cy, next_point[0] - cx)
        dir_length = math.hypot(next_point[0] - cx, next_point[1] - cy)
        if dir_length == 0:
            # Degenerate case; default to pointing along +X.
            heading = 0.0
        nx = -math.sin(heading)
        ny = math.cos(heading)

        left_offset = (width / 2) + rng.uniform(-lateral_jitter, lateral_jitter)
        right_offset = (width / 2) + rng.uniform(-lateral_jitter, lateral_jitter)

        left_x = cx + nx * left_offset
        left_y = cy + ny * left_offset
        right_x = cx - nx * right_offset
        right_y = cy - ny * right_offset

        if idx == 0:
            cones.append(("orange", left_x, left_y, heading))
            cones.append(("orange", right_x, right_y, heading))
        else:
            cones.append(("blue", left_x, left_y, heading))
            cones.append(("yellow", right_x, right_y, heading))

    return cones


def build_world_xml(
    world_name: str,
    cones: Iterable[Tuple[str, float, float, float]],
) -> str:
    header = dedent(
        f"""\
        <?xml version="1.0" ?>
        <sdf version="1.6">
          <world name="{world_name}">
            <gravity>0 0 -9.81</gravity>
            <magnetic_field>0 0 0</magnetic_field>
            <include>
              <uri>model://ground_plane</uri>
            </include>
            <include>
              <uri>model://sun</uri>
            </include>
        """
    )

    models = "\n".join(
        _cone_model(f"cone_{idx}", color, (x, y, yaw))
        for idx, (color, x, y, yaw) in enumerate(cones)
    )

    footer = "\n  </world>\n</sdf>\n"
    return header + models + footer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a cone track Gazebo world from a deterministic seed."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("worlds/seeded_cones.world"),
        help="Destination SDF world path (directories are created automatically).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument(
        "--pairs",
        type=int,
        default=15,
        help="Number of cone pairs to place (left/right).",
    )
    parser.add_argument(
        "--spacing",
        type=float,
        default=1.0,
        help="Average arc length between cone pairs along the loop (meters).",
    )
    parser.add_argument(
        "--track-width",
        type=float,
        default=1.8,
        help="Distance between left/right cone centerlines in meters.",
    )
    parser.add_argument(
        "--lateral-jitter",
        type=float,
        default=0.25,
        help="Maximum random lateral offset (meters) applied to each cone.",
    )
    parser.add_argument(
        "--world-name",
        default="seeded_cone_track",
        help="Name to embed inside the SDF <world> tag.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rng = random.Random(args.seed)

    cones = _generate_layout(
        pairs=args.pairs,
        spacing=args.spacing,
        width=args.track_width,
        lateral_jitter=args.lateral_jitter,
        rng=rng,
    )

    sdf = build_world_xml(args.world_name, cones)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(sdf)
    print(f"Wrote {args.output} with {len(cones)} cones (seed={args.seed}).")


if __name__ == "__main__":
    main()
