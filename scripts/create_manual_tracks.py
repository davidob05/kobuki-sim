#!/usr/bin/env python3
"""Write five curated cone-track Gazebo worlds (track_1.world .. track_5.world)."""

from __future__ import annotations

import argparse
import math
import random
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
    furniture: Iterable[str],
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
        [
            *(
                _cone_model(f"{world_name}_cone_{idx}", color, (x, y, yaw))
                for idx, (color, x, y, yaw) in enumerate(cones)
            ),
            *furniture,
        ]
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


def _distance_point_to_segment(
    px: float, py: float, ax: float, ay: float, bx: float, by: float
) -> float:
    seg_x = bx - ax
    seg_y = by - ay
    seg_len_sq = seg_x * seg_x + seg_y * seg_y
    if seg_len_sq == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * seg_x + (py - ay) * seg_y) / seg_len_sq))
    proj_x = ax + t * seg_x
    proj_y = ay + t * seg_y
    return math.hypot(px - proj_x, py - proj_y)


def _is_clear_of_track(
    x: float, y: float, points: Sequence[Tuple[float, float]], track_width: float, clearance: float
) -> bool:
    inflated_half_width = (track_width / 2.0) + clearance
    for start, end in zip(points, points[1:]):
        if _distance_point_to_segment(x, y, start[0], start[1], end[0], end[1]) < inflated_half_width:
            return False
    return True


def _random_positions(
    points: Sequence[Tuple[float, float]],
    track_width: float,
    rng: random.Random,
    count: int,
    min_spacing: float,
    clearance: float,
    margin: float,
) -> List[Tuple[float, float, float]]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    min_x, max_x = min(xs) - margin, max(xs) + margin
    min_y, max_y = min(ys) - margin, max(ys) + margin

    positions: List[Tuple[float, float, float]] = []
    attempts = 0
    max_attempts = 800
    while len(positions) < count and attempts < max_attempts:
        attempts += 1
        candidate = (rng.uniform(min_x, max_x), rng.uniform(min_y, max_y), rng.uniform(-math.pi, math.pi))
        cx, cy, _ = candidate
        if not _is_clear_of_track(cx, cy, points, track_width, clearance):
            continue
        if any(math.hypot(cx - ox, cy - oy) < min_spacing for ox, oy, _ in positions):
            continue
        positions.append(candidate)
    return positions


def _desk_model(name: str, pose: Tuple[float, float, float]) -> str:
    x, y, yaw = pose
    top_size = "1.0 0.6 0.05"
    leg_height = 0.7
    leg_radius = 0.06
    foot_radius = 0.18
    foot_thickness = 0.04
    return dedent(
        f"""
        <model name="{name}">
          <static>true</static>
          <pose>{x:.3f} {y:.3f} 0 0 0 {yaw:.3f}</pose>
          <link name="desk">
            <collision name="top_collision">
              <pose>0 0 {leg_height + float(top_size.split()[2]) / 2:.3f} 0 0 0</pose>
              <geometry>
                <box><size>{top_size}</size></box>
              </geometry>
            </collision>
            <visual name="top_visual">
              <pose>0 0 {leg_height + float(top_size.split()[2]) / 2:.3f} 0 0 0</pose>
              <geometry>
                <box><size>{top_size}</size></box>
              </geometry>
              <material>
                <ambient>0.4 0.3 0.25 1</ambient>
                <diffuse>0.5 0.4 0.3 1</diffuse>
              </material>
            </visual>
            <collision name="leg_collision">
              <pose>0 0 {leg_height / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{leg_radius}</radius><length>{leg_height}</length></cylinder>
              </geometry>
            </collision>
            <visual name="leg_visual">
              <pose>0 0 {leg_height / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{leg_radius}</radius><length>{leg_height}</length></cylinder>
              </geometry>
              <material>
                <ambient>0.25 0.25 0.25 1</ambient>
                <diffuse>0.3 0.3 0.3 1</diffuse>
              </material>
            </visual>
            <collision name="foot_collision">
              <pose>0 0 {foot_thickness / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{foot_radius}</radius><length>{foot_thickness}</length></cylinder>
              </geometry>
            </collision>
            <visual name="foot_visual">
              <pose>0 0 {foot_thickness / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{foot_radius}</radius><length>{foot_thickness}</length></cylinder>
              </geometry>
              <material>
                <ambient>0.35 0.35 0.35 1</ambient>
                <diffuse>0.4 0.4 0.4 1</diffuse>
              </material>
            </visual>
          </link>
        </model>
        """
    ).strip()


def _chair_model(name: str, pose: Tuple[float, float, float]) -> str:
    x, y, yaw = pose
    seat_size = "0.5 0.5 0.08"
    back_size = "0.5 0.05 0.4"
    column_height = 0.45
    column_radius = 0.04
    base_radius = 0.2
    base_thickness = 0.05
    wheel_radius = 0.03
    wheel_offset = 0.02
    wheel_snippets = []
    for i, angle in enumerate([0, math.pi * 0.4, math.pi * 0.8, math.pi * 1.2, math.pi * 1.6]):
        wx = (base_radius - wheel_radius) * math.cos(angle)
        wy = (base_radius - wheel_radius) * math.sin(angle)
        wheel_snippets.append(
            f"""
            <collision name="wheel_collision_{i}">
              <pose>{wx:.3f} {wy:.3f} {wheel_radius + wheel_offset:.3f} 0 0 0</pose>
              <geometry>
                <sphere><radius>{wheel_radius}</radius></sphere>
              </geometry>
            </collision>
            <visual name="wheel_visual_{i}">
              <pose>{wx:.3f} {wy:.3f} {wheel_radius + wheel_offset:.3f} 0 0 0</pose>
              <geometry>
                <sphere><radius>{wheel_radius}</radius></sphere>
              </geometry>
              <material>
                <ambient>0.1 0.1 0.1 1</ambient>
                <diffuse>0.12 0.12 0.12 1</diffuse>
              </material>
            </visual>
            """
        )

    return dedent(
        f"""
        <model name="{name}">
          <static>true</static>
          <pose>{x:.3f} {y:.3f} 0 0 0 {yaw:.3f}</pose>
          <link name="chair">
            <collision name="column_collision">
              <pose>0 0 {column_height / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{column_radius}</radius><length>{column_height}</length></cylinder>
              </geometry>
            </collision>
            <visual name="column_visual">
              <pose>0 0 {column_height / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{column_radius}</radius><length>{column_height}</length></cylinder>
              </geometry>
              <material>
                <ambient>0.25 0.25 0.3 1</ambient>
                <diffuse>0.3 0.3 0.35 1</diffuse>
              </material>
            </visual>
            <collision name="base_collision">
              <pose>0 0 {base_thickness / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{base_radius}</radius><length>{base_thickness}</length></cylinder>
              </geometry>
            </collision>
            <visual name="base_visual">
              <pose>0 0 {base_thickness / 2:.3f} 0 0 0</pose>
              <geometry>
                <cylinder><radius>{base_radius}</radius><length>{base_thickness}</length></cylinder>
              </geometry>
              <material>
                <ambient>0.15 0.15 0.18 1</ambient>
                <diffuse>0.2 0.2 0.25 1</diffuse>
              </material>
            </visual>
            <collision name="seat_collision">
              <pose>0 0 {column_height + float(seat_size.split()[2]) / 2:.3f} 0 0 0</pose>
              <geometry>
                <box><size>{seat_size}</size></box>
              </geometry>
            </collision>
            <visual name="seat_visual">
              <pose>0 0 {column_height + float(seat_size.split()[2]) / 2:.3f} 0 0 0</pose>
              <geometry>
                <box><size>{seat_size}</size></box>
              </geometry>
              <material>
                <ambient>0.2 0.2 0.25 1</ambient>
                <diffuse>0.25 0.25 0.3 1</diffuse>
              </material>
            </visual>
            <collision name="back_collision">
              <pose>0 -0.225 {column_height + float(seat_size.split()[2]) + float(back_size.split()[2]) / 2:.3f} 0 0 0</pose>
              <geometry>
                <box><size>{back_size}</size></box>
              </geometry>
            </collision>
            <visual name="back_visual">
              <pose>0 -0.225 {column_height + float(seat_size.split()[2]) + float(back_size.split()[2]) / 2:.3f} 0 0 0</pose>
              <geometry>
                <box><size>{back_size}</size></box>
              </geometry>
              <material>
                <ambient>0.2 0.2 0.25 1</ambient>
                <diffuse>0.25 0.25 0.3 1</diffuse>
              </material>
            </visual>
            {"".join(wheel_snippets)}
          </link>
        </model>
        """
    ).strip()


def _build_furniture(world_name: str, points: Sequence[Tuple[float, float]], track_width: float) -> List[str]:
    rng = random.Random()
    furniture: List[str] = []
    occupied: List[Tuple[float, float, float]] = []

    desks = _random_positions(points, track_width, rng, count=6, min_spacing=1.0, clearance=1.0, margin=3.0)
    occupied.extend(desks)
    furniture.extend(
        _desk_model(f"{world_name}_desk_{idx}", pose) for idx, pose in enumerate(desks)
    )

    chairs = _random_positions(
        points, track_width, rng, count=10, min_spacing=0.8, clearance=0.9, margin=3.0
    )
    # avoid overlapping with desks
    chairs = [
        pose
        for pose in chairs
        if all(math.hypot(pose[0] - ox, pose[1] - oy) >= 0.8 for ox, oy, _ in occupied)
    ]
    furniture.extend(
        _chair_model(f"{world_name}_chair_{idx}", pose) for idx, pose in enumerate(chairs)
    )
    return furniture


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for track_id, spec in TRACK_LIBRARY.items():
        cones = _build_cones(spec["points"], spec["spacing"], spec["track_width"])
        world_name = spec["name"]
        furniture = _build_furniture(world_name, spec["points"], spec["track_width"])
        sdf = _build_world_xml(world_name, cones, furniture)
        output_path = args.output_dir / f"track_{track_id}.world"
        output_path.write_text(sdf)
        print(
            f"Wrote {output_path} with {len(cones)} cones "
            f"(track='{world_name}', width={spec['track_width']}m)."
        )


if __name__ == "__main__":
    main()
