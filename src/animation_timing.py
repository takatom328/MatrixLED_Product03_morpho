from dataclasses import dataclass
import math


@dataclass(frozen=True)
class PoseSample:
    pose_index: int
    pose_progress: float
    cycle_progress: float
    flap_phase: float
    flap_amount: float
    flap_velocity: float
    flap_response: float


@dataclass(frozen=True)
class LoopState:
    phase_name: str
    loop_phase: float
    phase_progress: float
    butterfly_visibility: float
    butterfly_color_strength: float
    butterfly_edge_strength: float
    water_merge_strength: float
    ripple_intensity_scale: float
    marble_visibility: float = 0.0
    marble_to_butterfly: float = 0.0
    marble_dissolve: float = 0.0
    marble_fade: float = 0.0
    mercury_visibility: float = 0.0
    mercury_to_marble: float = 0.0
    marble_to_mercury: float = 0.0
    fracture_visibility: float = 0.0
    fracture_emergence: float = 0.0
    fracture_dissolution: float = 0.0
    chromatic_mercury_to_marble: float = 0.0
    chromatic_marble_birth: float = 0.0
    chromatic_emergence: float = 0.0
    chromatic_visible: float = 0.0
    chromatic_dissolution: float = 0.0
    chromatic_attraction: float = 0.0
    prism_flash: float = 0.0


def _default_sample() -> PoseSample:
    return PoseSample(
        pose_index=0,
        pose_progress=0.0,
        cycle_progress=0.0,
        flap_phase=0.0,
        flap_amount=1.0,
        flap_velocity=0.0,
        flap_response=0.0,
    )


def _pose_at(elapsed: float, frame_hold_seconds: tuple[float, ...]) -> tuple[int, float, float]:
    durations = tuple(max(0.001, duration) for duration in frame_hold_seconds)
    total = sum(durations)
    cycle_time = elapsed % total

    cursor = 0.0
    for index, duration in enumerate(durations):
        next_cursor = cursor + duration
        if cycle_time < next_cursor:
            return index, (cycle_time - cursor) / duration, cycle_time / total
        cursor = next_cursor

    return len(durations) - 1, 1.0, 1.0


def _flap_amount(pose_index: int, pose_progress: float) -> float:
    pose_amounts = (1.0, 0.62, 0.0, 0.74)
    current = pose_amounts[pose_index % len(pose_amounts)]
    next_amount = pose_amounts[(pose_index + 1) % len(pose_amounts)]
    return current + (next_amount - current) * pose_progress


def sample_pose(
    elapsed: float,
    frame_hold_seconds: tuple[float, ...],
    response_delay_sec: float = 0.0,
    response_smoothing: float = 0.12,
    response_decay: float = 0.9,
) -> PoseSample:
    """Return the current pose for a non-uniform animation loop."""
    if not frame_hold_seconds:
        return _default_sample()

    pose_index, pose_progress, cycle_progress = _pose_at(elapsed, frame_hold_seconds)
    flap_amount = _flap_amount(pose_index, pose_progress)
    flap_phase = cycle_progress

    delayed_time = max(0.0, elapsed - max(0.0, response_delay_sec))
    delayed_index, delayed_progress, _ = _pose_at(delayed_time, frame_hold_seconds)
    delayed_amount = _flap_amount(delayed_index, delayed_progress)
    dt = max(0.001, elapsed - delayed_time)
    flap_velocity = (flap_amount - delayed_amount) / dt

    smoothing = max(0.001, response_smoothing)
    raw_response = min(1.0, abs(flap_velocity) * smoothing)
    flap_response = raw_response * max(0.0, min(1.0, response_decay))

    return PoseSample(
        pose_index=pose_index,
        pose_progress=pose_progress,
        cycle_progress=cycle_progress,
        flap_phase=flap_phase,
        flap_amount=flap_amount,
        flap_velocity=flap_velocity,
        flap_response=flap_response,
    )


def cycle_duration(frame_hold_seconds: tuple[float, ...]) -> float:
    return sum(max(0.001, duration) for duration in frame_hold_seconds)


def _smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def sample_loop_state(
    elapsed: float,
    total_duration: float,
    phase_ratios: tuple[float, ...],
    color_reveal_delay: float,
    water_only_ripple_intensity: float,
    visible_butterfly_ripple_intensity: float,
) -> LoopState:
    duration = max(0.001, total_duration)
    loop_phase = (elapsed % duration) / duration
    ratio_sum = sum(max(0.0, ratio) for ratio in phase_ratios) or 1.0
    normalized = tuple(max(0.0, ratio) / ratio_sum for ratio in phase_ratios)
    if len(normalized) >= 8:
        names = (
            "garden_stone_ambience",
            "mercury_mirror_liquid",
            "mercury_to_marble",
            "marble_birth",
            "marble_to_butterfly",
            "butterfly_visible",
            "butterfly_to_marble",
            "marble_to_mercury_or_fade",
        )
    elif len(normalized) >= 6:
        names = (
            "water_only",
            "marble_birth",
            "marble_to_butterfly",
            "butterfly_visible",
            "butterfly_to_marble",
            "marble_fade_to_water",
        )
    else:
        names = ("water_only", "emergence", "visible_butterfly", "dissolution", "back_to_water")

    cursor = 0.0
    phase_name = names[-1]
    phase_progress = 0.0
    for name, ratio in zip(names, normalized):
        next_cursor = cursor + ratio
        if loop_phase <= next_cursor or name == names[-1]:
            phase_name = name
            phase_progress = 0.0 if ratio <= 0 else (loop_phase - cursor) / ratio
            break
        cursor = next_cursor

    phase_progress = max(0.0, min(1.0, phase_progress))
    mercury_visibility = 0.0
    mercury_to_marble = 0.0
    marble_to_mercury = 0.0
    chromatic_mercury_to_marble = 0.0
    chromatic_marble_birth = 0.0
    chromatic_emergence = 0.0
    chromatic_visible = 0.0
    chromatic_dissolution = 0.0
    chromatic_attraction = 0.0
    prism_flash = 0.0

    if phase_name in ("water_only", "garden_stone_ambience"):
        visibility = 0.0
        color = 0.0
        edge = 0.0
        water_merge = 1.0
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        fracture_visibility = 0.0
        fracture_emergence = 0.0
        fracture_dissolution = 0.0
    elif phase_name == "mercury_mirror_liquid":
        eased = _smoothstep(phase_progress)
        visibility = 0.0
        color = 0.0
        edge = 0.0
        water_merge = 1.0
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        mercury_visibility = eased
        mercury_to_marble = 0.0
        marble_to_mercury = 0.0
        fracture_visibility = 0.0
        fracture_emergence = 0.0
        fracture_dissolution = 0.0
    elif phase_name == "mercury_to_marble":
        eased = _smoothstep(phase_progress)
        visibility = 0.0
        color = 0.0
        edge = eased * 0.08
        water_merge = 1.0
        marble_visibility = eased * 0.72
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        mercury_visibility = 1.0 - eased * 0.46
        mercury_to_marble = eased
        marble_to_mercury = 0.0
        fracture_visibility = eased * 0.08
        fracture_emergence = 0.0
        fracture_dissolution = 0.0
        chromatic_mercury_to_marble = eased
        chromatic_attraction = eased * 0.12
    elif phase_name == "marble_birth":
        eased = _smoothstep(phase_progress)
        visibility = 0.0
        color = 0.0
        edge = eased * 0.15
        water_merge = 1.0
        marble_visibility = eased
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        fracture_visibility = eased * 0.22
        fracture_emergence = eased * 0.22
        fracture_dissolution = 0.0
        chromatic_marble_birth = eased
        chromatic_attraction = eased * 0.24
    elif phase_name == "marble_to_butterfly":
        eased = _smoothstep(phase_progress)
        visibility = eased
        edge = _smoothstep(min(1.0, phase_progress + 0.32))
        color = _smoothstep((phase_progress - color_reveal_delay) / max(0.001, 1.0 - color_reveal_delay))
        water_merge = 1.0 - eased * 0.75
        marble_visibility = 1.0 - eased * 0.35
        marble_to_butterfly = eased
        marble_dissolve = 0.0
        marble_fade = 0.0
        pulse = math.sin(phase_progress * math.pi)
        fracture_visibility = max(0.18, pulse) * (0.72 + 0.28 * edge)
        fracture_emergence = fracture_visibility
        fracture_dissolution = 0.0
        chromatic_emergence = max(0.22, pulse) * (0.68 + 0.32 * edge)
        chromatic_attraction = eased
        prism_flash = math.exp(-((phase_progress - 0.34) / 0.16) ** 2)
    elif phase_name == "butterfly_visible":
        visibility = 1.0
        color = 1.0
        edge = 1.0
        water_merge = 0.0
        marble_visibility = 0.0
        marble_to_butterfly = 1.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        fracture_visibility = 0.10
        fracture_emergence = 0.0
        fracture_dissolution = 0.0
        chromatic_visible = 1.0
        chromatic_attraction = 1.0
    elif phase_name == "butterfly_to_marble":
        eased = _smoothstep(phase_progress)
        visibility = 1.0 - eased * 0.8
        color = 1.0 - _smoothstep(min(1.0, phase_progress * 1.45))
        edge = 1.0 - _smoothstep(max(0.0, (phase_progress - 0.42) / 0.58))
        water_merge = eased
        marble_visibility = eased
        marble_to_butterfly = 1.0 - eased * 0.65
        marble_dissolve = eased
        marble_fade = 0.0
        pulse = math.sin(phase_progress * math.pi)
        fracture_visibility = max(0.16, pulse) * (0.65 + 0.35 * eased)
        fracture_emergence = 0.0
        fracture_dissolution = fracture_visibility
        chromatic_dissolution = max(0.22, pulse) * (0.62 + 0.38 * eased)
        chromatic_attraction = 1.0 - eased * 0.42
        prism_flash = math.exp(-((phase_progress - 0.26) / 0.14) ** 2)
    elif phase_name == "marble_fade_to_water":
        eased = _smoothstep(phase_progress)
        visibility = 0.0
        color = 0.0
        edge = 0.0
        water_merge = 1.0
        marble_visibility = 1.0 - eased
        marble_to_butterfly = 0.0
        marble_dissolve = 1.0
        marble_fade = eased
        fracture_visibility = (1.0 - eased) * 0.18
        fracture_emergence = 0.0
        fracture_dissolution = fracture_visibility
    elif phase_name == "marble_to_mercury_or_fade":
        eased = _smoothstep(phase_progress)
        visibility = 0.0
        color = 0.0
        edge = 0.0
        water_merge = 1.0
        marble_visibility = 1.0 - eased * 0.78
        marble_to_butterfly = 0.0
        marble_dissolve = 1.0
        marble_fade = eased * 0.80
        mercury_visibility = eased * 0.58
        mercury_to_marble = 1.0 - eased
        marble_to_mercury = eased
        fracture_visibility = (1.0 - eased) * 0.16
        fracture_emergence = 0.0
        fracture_dissolution = fracture_visibility
        chromatic_dissolution = (1.0 - eased) * 0.42
        chromatic_mercury_to_marble = (1.0 - eased) * 0.22
        chromatic_attraction = 0.08
    elif phase_name == "emergence":
        eased = _smoothstep(phase_progress)
        visibility = eased
        edge = _smoothstep(min(1.0, phase_progress + 0.28))
        color = _smoothstep((phase_progress - color_reveal_delay) / max(0.001, 1.0 - color_reveal_delay))
        water_merge = 1.0 - eased * 0.75
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        pulse = math.sin(phase_progress * math.pi)
        fracture_visibility = max(0.12, pulse) * 0.62
        fracture_emergence = fracture_visibility
        fracture_dissolution = 0.0
        chromatic_emergence = max(0.18, pulse) * 0.62
        chromatic_attraction = eased
    elif phase_name == "visible_butterfly":
        visibility = 1.0
        color = 1.0
        edge = 1.0
        water_merge = 0.0
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        fracture_visibility = 0.10
        fracture_emergence = 0.0
        fracture_dissolution = 0.0
        chromatic_visible = 1.0
        chromatic_attraction = 1.0
    elif phase_name == "dissolution":
        eased = _smoothstep(phase_progress)
        visibility = 1.0 - eased
        color = 1.0 - _smoothstep(min(1.0, phase_progress * 1.35))
        edge = 1.0 - _smoothstep(max(0.0, (phase_progress - 0.28) / 0.72))
        water_merge = eased
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        pulse = math.sin(phase_progress * math.pi)
        fracture_visibility = max(0.12, pulse) * 0.60
        fracture_emergence = 0.0
        fracture_dissolution = fracture_visibility
        chromatic_dissolution = max(0.18, pulse) * 0.60
        chromatic_attraction = 1.0 - eased * 0.55
        prism_flash = math.exp(-((phase_progress - 0.30) / 0.17) ** 2)
    else:
        visibility = 0.0
        color = 0.0
        edge = 0.0
        water_merge = 1.0
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
        fracture_visibility = 0.0
        fracture_emergence = 0.0
        fracture_dissolution = 0.0

    ripple_scale = water_only_ripple_intensity + (
        visible_butterfly_ripple_intensity - water_only_ripple_intensity
    ) * visibility

    return LoopState(
        phase_name=phase_name,
        loop_phase=loop_phase,
        phase_progress=phase_progress,
        butterfly_visibility=visibility,
        butterfly_color_strength=color,
        butterfly_edge_strength=edge,
        water_merge_strength=water_merge,
        ripple_intensity_scale=max(0.0, ripple_scale),
        marble_visibility=marble_visibility,
        marble_to_butterfly=marble_to_butterfly,
        marble_dissolve=marble_dissolve,
        marble_fade=marble_fade,
        mercury_visibility=mercury_visibility,
        mercury_to_marble=mercury_to_marble,
        marble_to_mercury=marble_to_mercury,
        fracture_visibility=fracture_visibility,
        fracture_emergence=fracture_emergence,
        fracture_dissolution=fracture_dissolution,
        chromatic_mercury_to_marble=chromatic_mercury_to_marble,
        chromatic_marble_birth=chromatic_marble_birth,
        chromatic_emergence=chromatic_emergence,
        chromatic_visible=chromatic_visible,
        chromatic_dissolution=chromatic_dissolution,
        chromatic_attraction=chromatic_attraction,
        prism_flash=prism_flash,
    )
