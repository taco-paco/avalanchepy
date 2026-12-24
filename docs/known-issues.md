# Known issues & gaps

Found during the 2026-12-22 review. B1–B4 are fixed (see the end of this file). Everything else is open. Each entry has: where, what, evidence, impact.

## Confirmed bugs

### B5. Hardcoded static fee
- `build_add_permissionless_delegator_tx` burns a fixed `10000` nAVAX.
- Since **Etna** (Dec 2024, ACP-103), P-Chain fees are **dynamic**: `fee = gas(complexity(tx)) × gas_price`. avalanchejs `vms/pvm/txs/fee/{complexity,calculator}.ts` and avalanchego `vms/platformvm/txs/fee/` implement it. The live inputs come from `platform.getFeeConfig` (weights, ...) + `platform.getFeeState` (current price/capacity). Complexity depends on the **final** tx (number of inputs, outputs, signatures), so the Etna builder iterates spend ↔ fee.
- Impact: txs may be underpaid and rejected, or need to be overpaid.
- Mitigation: Etna-builder port (prerequisite for every new tx type).

## Test coverage TODOs (must close)

Open tests for the locked-UTXO (`StakeableLockIn`) path, found while fixing B2. Each one must be added. Don't drop them.

- [ ] **T1. Delegator tx round-trip with a `StakeableLockIn` input.** Goes in `tests/types/avax/test_add_permissionless_delegator_tx.py`. avalanchejs has no fixture with this input, so build the vector from `TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW` with one input's `TransferInput` (type 5) swapped for `StakeableLockIn` (type 21) bytes (`stakeableLockInBytes()`). Assert deserialize → serialize is byte-identical, plus the `pack_prefix` and `pack_codec` variants. Not blocked.
- [x] **T2. End-to-end `build_add_permissionless_delegator_tx` with a still-locked UTXO.** Done with the B4 fix: `test_build_add_permissionless_delegator_tx_with_locked_utxo` in `tests/transaction_builder/test_avax_transaction_builder.py`. It also checks value conservation, a codec round-trip of the built tx, and `get_signers()`.
- [x] **T3. `get_signers()` on a delegator tx that spends a locked UTXO.** Done with the B3 fix: `test_get_signers_with_locked_utxo` in `tests/types/avax/test_add_permissionless_delegator_tx.py`.

## Gaps / limitations

- **G1.** `SpendOptions.change_addresses`, `threshold`, `locktime` are ignored. Change and stake owners are always `from_addresses[0]` with threshold 1.
- **G2.** `PClient.get_utxos` has no pagination (`endIndex`), and it strips the codec version blindly without checking that it's 0.
- **G3.** `Signable.extract_signers` handles only `base_tx.inputs`. There's no hook for auth credentials (SubnetAuth/DisableAuth/Auth) or ImportTx imported inputs.
- **G4.** `Base58Check.decode` doesn't verify the checksum. `NodeId.from_string` doesn't either.
- **G5.** `Address.to_json()` defaults to `hrp="fuji"` and chain `"P"`, so mainnet addresses render with the wrong HRP.
- **G6.** `AVM_CODEC` puts `avax.BaseTx` at index 0. It only works because it's never used to parse AVM txs.
- **G7.** Missing primitives for upcoming txs: `Bytes` (u32-len), `String` (u16-len), BLS pubkey/sig/PoP, `secp256k1fx.Input`.
- **G8.** `_type` collisions: `TransferableOutput`/`TransferableInput` reuse `TransferOutput`/`TransferInput` symbols. It's harmless today, but it'd break if they're ever prefix-packed or if the registry starts validating uniqueness.
- **G9.** `GetTxStatusResponse.status` literal has `"Dropped"` twice and lacks `"Unknown"`.

## Packaging / tooling

- **P1.** `pydantic` is imported everywhere but **not declared** in `pyproject.toml`.
- **P2.** `secp256k1` is declared but never imported (signing is external). Consider removing it, or adding signing.
- **P3.** No `[build-system]` table. The `[tool.poetry]` + `[project]` mix is half-migrated. Deps sit in a non-main poetry group (`avalanchepy`), so a plain `pip install .` won't pull them.
- **P4.** There's no documented, working one-command dev setup. Because of P1/P3, `poetry install` / `pip install .` don't pull all dependencies; contributors install them manually (see `CLAUDE.md`).
- **P5.** `build/`, `dist/`, `*.egg-info` and `.idea/` exist in the working tree (they are ignored).
- **P6.** Module name typo `avalanchepy/contants.py`. Renaming it is a public-API change.

## Fixed

- **B1.** `SignedTx.id()` left out the 2-byte codec version, so locally computed tx IDs didn't match the chain's. It now hashes the full signed bytes, as avalanchego's `txs/tx.go: SetBytes` does. Commit `50cb14b`.
- **B2.** Still-locked `StakeableLockOut` UTXOs were spent with a plain `TransferInput`, which the node rejects. Added `StakeableLockIn` (type 21); `use_spendable_locked_utxo` now wraps those inputs with the UTXO's locktime. Commit `3f0ecf5`.
- **B3.** `Utxo.get_output_owners()` raised `AttributeError` for `StakeableLockOut`, which broke `get_signers()` for locked inputs. Commit `e9708b8`.
- **B4.** A typo in `use_unlocked_utxo` (`options.minIssuanceTime` instead of `min_issuance_time`) raised `AttributeError` whenever the UTXO set held any `StakeableLockOut`. So no delegation involving locked UTXOs could be built. Branch `fix/unlocked-utxo-min-issuance-time`.
