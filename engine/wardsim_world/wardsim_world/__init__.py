# SPDX-License-Identifier: Apache-2.0
"""The world layer (ARCHITECTURE §6): facility, people, patients, work, demand, placement and
booking, disruptions.

It knows about hospitals in general and about no particular kind of unit or service (design
rule 9). It calls behaviour through the interfaces in ``wardsim_plugins`` and never imports an
implementation.
"""

__all__: list[str] = []
