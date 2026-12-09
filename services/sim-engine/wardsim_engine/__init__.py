# SPDX-License-Identifier: Apache-2.0
"""The engine service for the full-hospital simulator.

This is the process that hosts the kernel, the world and the plug-ins (ARCHITECTURE §3): it owns
a run's lifecycle and answers the control face over NATS. The libraries it hosts live under
``engine/``; this package is only the wiring.

Until the v0.5 engine is retired (phase H22) the service hosts whichever engine the
``WARDSIM_ENGINE`` setting names: ``v05`` (the default) or ``hospital``.
"""

__all__: list[str] = []
