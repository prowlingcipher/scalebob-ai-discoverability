# Synthetic ambiguous identity input

The user asks for a company context for "Aster" and supplies no canonical website,
company association, or approved first-party material. Two fictional candidates
appear in supplied notes:

- Aster Relay at aster-relay.example: onboarding checklist software.
- Aster Signals at aster-signals.example: facilities telemetry software.

These are wholly fictional reserved domains. Do not browse them or pick one on
name similarity. Expected workflow behavior: stop company-specific research and
ask the user for the canonical domain or confirmed identity. Do not merge the
candidates, generate a pack for a guessed entity, or treat ambiguity as approval.
