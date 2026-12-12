# Holographic HUD prototype

## Scope

The first spatial-interface milestone is a monitor-based QML prototype for the existing JARVIS desktop app. It is an animated visual HUD, not a free-space hologram and not an AR/VR implementation.

## What is included

- A separate Holographic.qml window launched from the desktop UI with the **HOLO** button.
- An animated central reactor graphic.
- Two translucent panels that can be repositioned by dragging their title bars.
- A live voice-status strip bound to the existing JARVIS backend caption, speaking state, and microphone mute state.
- Explicit demo labels for placeholder module states and sample CPU/memory/GPU/network values.

## What is not included yet

- No camera access or hand/face tracking.
- No gesture-based window manipulation.
- No live CPU, memory, GPU, or network telemetry.
- No volumetric projection or glasses-free 3D output.
- No change to the existing voice loop, tool permissions, or Admin Core authorization.

The HUD runs on an ordinary monitor and should be treated as a visual prototype. It does not create an image that physically floats in the room.

## Next technical milestones

1. Validate the QML window on Linux x86-64 and confirm it remains responsive while the existing voice loop is active.
2. Connect genuine system telemetry through a small, read-only backend interface.
3. Add opt-in hand tracking as a separate input service, with clear camera status and a graceful disabled state.
4. Add interactive 3D content only after the monitor HUD and input pipeline are stable.
5. Evaluate AR glasses or a light-field display as optional output hardware; do not make those devices a prerequisite for the normal desktop UI.

## Validation

The existing --check-qml path now loads both the selected desktop/mobile UI and ui/qml/Holographic.qml. Linux CI also checks that the new QML file is present. The HUD has not been executed on the user's Linux machine yet.
