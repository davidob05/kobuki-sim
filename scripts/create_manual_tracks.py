#!/usr/bin/env python3
"""Write five curated cone-track Gazebo worlds (track_1.world .. track_5.world)."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from textwrap import dedent
from typing import Iterable, List, Sequence, Tuple


_RGBA_BY_COLOR = {
    "yellow": "1.0 0.8 0.1 1.0",
    "blue": "0.2 0.4 1.0 1.0",
    "orange": "1.0 0.5 0.0 1.0",
}

# Mesh ships with an internal scale of 10 (~0.5 m tall). Keep height close to
# baseline but widen the footprint slightly.
_CONE_SCALE_XY = 2.9
_CONE_SCALE_Z = 1.8


TRACK_LIBRARY = {
    1: {
        "name": "standard_loop",
        "points": [
            (0.0, 0.0),
            (4.5, 0.0),
            (6.0, 1.5),
            (6.0, 3.5),
            (4.5, 5.0),
            (0.0, 5.0),
            (-1.5, 3.5),
            (-1.5, 1.5),
            (0.0, 0.0),
        ],
        "spacing": 1.0,
        "track_width": 1.6,
    },
    2: {
        "name": "hairpin_return",
        "points": [
            (0.0, 0.0),
            (5.5, 0.0),
            (7.0, 0.4),
            (7.4, 2.5),
            (5.5, 4.5),
            (2.0, 4.5),
            (0.5, 3.8),
            (0.5, 2.0),
            (0.0, 0.0),
        ],
        "spacing": 0.9,
        "track_width": 1.5,
    },
    3: {
        "name": "switchback_mix",
        "points": [
            (0.0, 0.0),
            (2.5, 0.0),
            (4.2, -0.5),
            (5.0, 1.0),
            (3.0, 2.5),
            (4.8, 3.8),
            (3.5, 5.0),
            (0.5, 4.8),
            (-1.5, 3.2),
            (-0.5, 1.0),
            (0.0, 0.0),
        ],
        "spacing": 0.85,
        "track_width": 1.5,
    },
    4: {
        "name": "dogleg_dash",
        "points": [
            (0.0, 0.0),
            (3.5, 0.0),
            (6.0, 0.0),
            (7.0, 1.5),
            (5.5, 3.5),
            (2.0, 3.5),
            (1.0, 5.0),
            (-1.0, 5.0),
            (-2.0, 2.5),
            (-1.5, 0.5),
            (0.0, 0.0),
        ],
        "spacing": 0.9,
        "track_width": 1.6,
    },
    5: {
        "name": "horseshoe_run",
        "points": [
            (0.0, 0.0),
            (5.5, 0.0),
            (7.2, 0.6),
            (8.0, 2.5),
            (7.7, 4.5),
            (6.0, 6.0),
            (3.5, 3.0),
            (1.0, 2.5),
            (-1.0, 4.5),
            (-2.2, 3.5),
            (-1.8, 1.5),
            (0.0, 0.0),
        ],
        "spacing": 0.9,
        "track_width": 1.5,
    },

    6: {
        "name":"real_world_aproximation",
        "points": [
            (0.0,0.0),
            (1.0,0.0),
            (2.0,0.4),
            (3.0,1.2),
            (4.0,1.8),
            (5.0,2.5),
            (6.0,2.0),
            (7,1.0)
        ],
        "spacing": 0.9,
        "track_width": 1.5,
    }
}


def _cone_model(name: str, color: str, pose: Tuple[float, float, float]) -> str:
    rgba = _RGBA_BY_COLOR[color]
    x, y, yaw = pose
    mesh_uri = "model://construction_cone/meshes/construction_cone.dae"
    mesh_scale = f"{_CONE_SCALE_XY:g} {_CONE_SCALE_XY:g} {_CONE_SCALE_Z:g}"
    return dedent(
        f"""
        <model name="{name}">
          <static>true</static>
          <pose>{x:.3f} {y:.3f} 0.0 0 0 {yaw:.3f}</pose>
          <link name="body">
            <collision name="collision">
              <geometry>
                <mesh>
                  <uri>{mesh_uri}</uri>
                  <scale>{mesh_scale}</scale>
                </mesh>
              </geometry>
            </collision>
            <visual name="visual">
              <geometry>
                <mesh>
                  <uri>{mesh_uri}</uri>
                  <scale>{mesh_scale}</scale>
                </mesh>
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


def _resample_closed_polyline(
    points: Sequence[Tuple[float, float]],
    spacing: float,
) -> List[Tuple[float, float]]:
    #if points[0] != points[-1]:
     #   raise ValueError("Centerline must start and end at the same coordinate.")

    samples: List[Tuple[float, float]] = [points[0]]
    accumulated = 0.0
    for idx in range(1, len(points)):
        start = points[idx - 1]
        end = points[idx]
        seg_vec = (end[0] - start[0], end[1] - start[1])
        seg_len = math.hypot(*seg_vec)
        if seg_len == 0:
            continue
        direction = (seg_vec[0] / seg_len, seg_vec[1] / seg_len)
        traveled = 0.0
        while accumulated + (seg_len - traveled) >= spacing:
            remaining = spacing - accumulated
            traveled += remaining
            new_point = (
                start[0] + direction[0] * traveled,
                start[1] + direction[1] * traveled,
            )
            samples.append(new_point)
            accumulated = 0.0
        accumulated += seg_len - traveled

    if len(samples) < 3:
        raise ValueError("Not enough samples to form a loop.")
    return samples


def _build_cones(
    points: Sequence[Tuple[float, float]],
    spacing: float,
    track_width: float,
) -> List[Tuple[str, float, float, float]]:
    samples = _resample_closed_polyline(points, spacing)
    cones: List[Tuple[str, float, float, float]] = []

    for idx, (cx, cy) in enumerate(samples):
        next_point = samples[(idx + 1) % len(samples)]
        heading = math.atan2(next_point[1] - cy, next_point[0] - cx)
        normal = (-math.sin(heading), math.cos(heading))

        left_x = cx + normal[0] * (track_width / 2)
        left_y = cy + normal[1] * (track_width / 2)
        right_x = cx - normal[0] * (track_width / 2)
        right_y = cy - normal[1] * (track_width / 2)

        if idx == 0:
            cones.append(("orange", left_x, left_y, heading))
            cones.append(("orange", right_x, right_y, heading))
        else:
            cones.append(("blue", left_x, left_y, heading))
            cones.append(("yellow", right_x, right_y, heading))

    return cones


def _build_world_xml(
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
        _cone_model(f"{world_name}_cone_{idx}", color, (x, y, yaw))
        for idx, (color, x, y, yaw) in enumerate(cones)
    )

    footer = "\n  </world>\n</sdf>\n"
    return header + models + footer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create five named cone-track worlds (track_1.world .. track_5.world)."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("worlds"),
        help="Directory where track_<n>.world files will be written.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for track_id, spec in TRACK_LIBRARY.items():
        cones = _build_cones(spec["points"], spec["spacing"], spec["track_width"])
        world_name = spec["name"]
        sdf = _build_world_xml(world_name, cones)
        output_path = args.output_dir / f"track_{track_id}.world"
        output_path.write_text(sdf)
        print(
            f"Wrote {output_path} with {len(cones)} cones "
            f"(track='{world_name}', width={spec['track_width']}m)."
        )


if __name__ == "__main__":
    main()
