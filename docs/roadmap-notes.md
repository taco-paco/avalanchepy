# Roadmap notes (input for planning, NOT an agreed plan)

Goal: cover all user-issuable P-Chain txs. These are raw notes to turn into a plan together.

## Dependency layers

Each layer unlocks the txs listed for it. Layout details are in `tx-format-reference.md`.

| Layer | New building blocks | Unlocks (serialization only) |
|---|---|---|
| 0. Foundations | ~~fix B1–B4; `StakeableLockIn` (21); widen `TransferableInput.input`~~ (done); packaging P1; test T1 | correct delegator flow |
| 1. Plain | `Bytes`, `String` primitives | BaseTx (34, already registered), ImportTx (17), ExportTx (18), CreateSubnetTx (16) |
| 2. Subnet auth | `secp256k1fx.Input` (10) as SubnetAuth; auth-credential hook in `Signable` | AddSubnetValidatorTx (13), RemoveSubnetValidatorTx (23), CreateChainTx (15), TransferSubnetOwnershipTx (33) |
| 3. BLS | `ProofOfPossession`, `Signer` (28), `SignerEmpty` (27) | **AddPermissionlessValidatorTx (25)** |
| 4. Etna L1 | `PChainOwner`, `L1Validator`, BlsSignature, warp `Bytes` message | ConvertSubnetToL1Tx (35), RegisterL1ValidatorTx (36), SetL1ValidatorWeightTx (37), IncreaseL1ValidatorBalanceTx (38), DisableL1ValidatorTx (39) |
| 5. Helicon | reuses 3 + 2 | AddAutoRenewedValidatorTx (40), SetAutoRenewedValidatorConfigTx (41) |
| 6. Parse-only | — | AddValidatorTx (12), AddDelegatorTx (14), TransformSubnetTx (24), AdvanceTimeTx (19), RewardValidatorTx (20), RewardAutoRenewedValidatorTx (42) |

## Cross-cutting decision points

1. **Builder strategy.** Should we port avalanchejs's **Etna builder** (`vms/pvm/etna-builder`, dynamic fees) to replace the legacy spend pipeline? Every new builder method depends on this. Alternative: serialization-only coverage first, builders later.
2. **Serialization-only vs. full builders.** Deciding per tx type: parse/serialize only, or `TransactionBuilder.build_*`?
3. **Signing.** Keep it external, or add an optional secp256k1 signer (pyproject already lists `secp256k1`)?
4. **Validation.** Mirror Go `SyntacticVerify` rules (sorted addresses, empty memo, etc.), or leave that to the node?
5. **Test vectors.** Use avalanchejs fixtures (layout) + a few real Fuji txs (end-to-end)? See `references.md`.
6. **Stale avalanchego checkout.** Pull it to get Helicon structs and Go-side JSON vectors.
7. **Refactors to consider before scaling to ~20 tx classes:** a small declarative field-spec helper to cut boilerplate (each tx is currently ~40 hand-written lines), and fixing the `_type` collisions (G8).

## Suggested first slice (for discussion)

Layer 0 + **AddPermissionlessValidatorTx (25)**. It's closest to the existing delegator code (same SubnetValidator/stake/rewards-owner shape, plus Signer), and it completes the staking use case. Then ImportTx/ExportTx, which are needed to move funds C↔P for staking.
