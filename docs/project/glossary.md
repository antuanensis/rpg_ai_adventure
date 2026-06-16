# Glossary

- **WorldContract**: The validated static definition of an adventure world.
- **GameSession**: A playable session seeded from a world and starting state.
- **Event**: An append-only record of a meaningful gameplay change.
- **Rule engine**: Deterministic code that resolves player actions into events
  or rejections.
- **State engine**: Deterministic code that rebuilds current state from the
  initial session plus events.
- **Proposal**: AI or tool output that has not yet been accepted as playable
  world data.
- **Accepted world**: A proposed world that parsed as a schema and passed
  validation.
- **Gothic manor**: The static example adventure used as a regression anchor.
