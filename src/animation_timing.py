from dataclasses import dataclass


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
    if len(normalized) >= 6:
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
    if phase_name == "water_only":
        visibility = 0.0
        color = 0.0
        edge = 0.0
        water_merge = 1.0
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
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
    elif phase_name == "butterfly_visible":
        visibility = 1.0
        color = 1.0
        edge = 1.0
        water_merge = 0.0
        marble_visibility = 0.0
        marble_to_butterfly = 1.0
        marble_dissolve = 0.0
        marble_fade = 0.0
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
    elif phase_name == "visible_butterfly":
        visibility = 1.0
        color = 1.0
        edge = 1.0
        water_merge = 0.0
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0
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
    else:
        visibility = 0.0
        color = 0.0
        edge = 0.0
        water_merge = 1.0
        marble_visibility = 0.0
        marble_to_butterfly = 0.0
        marble_dissolve = 0.0
        marble_fade = 0.0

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
    )
