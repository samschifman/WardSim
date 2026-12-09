# SPDX-License-Identifier: Apache-2.0
"""Moved to :mod:`wardsim_engine.nats_bridge`, which both engines use.

This module re-exports it so the v0.5 engine's imports keep working until it is retired (H22).
"""

from wardsim_engine.nats_bridge import CommandHandler, EventBridge, NatsBridge, NullBridge

__all__ = ["CommandHandler", "EventBridge", "NatsBridge", "NullBridge"]
