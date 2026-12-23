# Known issues & gaps

Found during the 2026-12-22 review. **None are fixed yet** (the repo was in a docs-only phase). Each entry has: where, what, evidence, impact.

## Confirmed bugs

### B1. `SignedTx.id()` omits the codec version: wrong tx ID
- `avalanchepy/types/avax/signed_tx.py` `id()` hashes `self.serialize(PVM_CODEC)`.
- Go `vms/platformvm/txs/tx.go: SetBytes` uses `TxID = sha256(signedBytes)`, where `signedBytes = Codec.Marshal(CodecVersion, tx)`, which **includes** the 2-byte version.
- Fix direction: `sha256(pack_codec_direct(PVM_CODEC, self))`.
- Impact: any locally computed tx ID won't match the chain's.

### B2. Locked UTXOs are spent with the wrong input type
- `transaction_builder/use_spendable_locked_utxo.py` builds a plain `Secp256k1TransferInput` for a `StakeableLockOut` UTXO.
- avalanchejs `useSpendableLockedUTXOs.ts` wraps it as `StakeableLockIn(locktime, TransferInput)` (type 21). avalanchego verifies that the input type matches the UTXO's output type.
- `StakeableLockIn` doesn't exist in the repo yet, and `TransferableInput.input` is typed as `Secp256k1TransferInput` only.
- Impact: any delegation that consumes still-locked stakeable UTXOs is rejected by the node.

### B3. `Utxo.get_output_owners()` crashes for `StakeableLockOut`
- `types/avax/utxo.py` uses `return self.transferable_output.output_owners`. `Utxo` has no such attribute.
- Should be `self.output.transferable_output.output_owners`.
- Impact: `get_signers()` raises `AttributeError` when any input spends a locked UTXO.

### B4. `use_unlocked_utxo` typo crashes on lock-expired UTXOs
- `transaction_builder/use_unlocked_utxo.py`: `params.options.minIssuanceTime` should be `min_issuance_time`.
- Impact: `AttributeError` whenever the UTXO set contains any `StakeableLockOut`.

### B5. Hardcoded static fee
- `build_add_permissionless_delegator_tx` burns a fixed `10000` nAVAX.
- Since **Etna** (Dec 2024, ACP-103), P-Chain fees are **dynamic**: `fee = gas(complexity(tx)) × gas_price`. avalanchejs `vms/pvm/txs/fee/{complexity,calculator}.ts` and avalanchego `vms/platformvm/txs/fee/` implement it. The live inputs come from `platform.getFeeConfig` (weights, ...) + `platform.getFeeState` (current price/capacity). Complexity depends on the **final** tx (number of inputs, outputs, signatures), so the Etna builder iterates spend ↔ fee.
- Impact: txs may be underpaid and rejected, or need to be overpaid.
- Mitigation: Etna-builder port (prerequisite for every new tx type).

## Test coverage TODOs (must close)

Open tests for the locked-UTXO (`StakeableLockIn`) path, found while fixing B2. Each one must be added. Don't drop them.

- [ ] **T1. Delegator tx round-trip with a `StakeableLockIn` input.** Goes in `tests/types/avax/test_add_permissionless_delegator_tx.py`. avalanchejs has no fixture with this input, so build the vector from `TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW` with one input's `TransferInput` (type 5) swapped for `StakeableLockIn` (type 21) bytes (`stakeableLockInBytes()`). Assert deserialize → serialize is byte-identical, plus the `pack_prefix` and `pack_codec` variants. Not blocked.
- [ ] **T2. End-to-end `build_add_permissionless_delegator_tx` with a still-locked UTXO** (plus an unlocked UTXO for the fee). Assert the locked input is `StakeableLockIn` with the UTXO's locktime, the stake outputs are `StakeableLockOut`, and the amounts are correct. Goes in `tests/transaction_builder/test_avax_transaction_builder.py`. **Blocked by B4** (the build currently crashes with `AttributeError: minIssuanceTime`). Add it on the B4 branch.
- [x] **T3. `get_signers()` on a delegator tx that spends a locked UTXO.** Done with the B3 fix: `test_get_signers_with_locked_utxo` in `tests/types/avax/test_add_permissionless_delegator_tx.py`. The tx is built by hand because the builder is still blocked by B4.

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
- **P4.** Poetry's global install on the dev machine is broken (it references a removed Python 3.13 brew framework). Use a plain venv (see `CLAUDE.md`).
- **P5.** `.venv` isn't in `.gitignore`. `build/`, `dist/`, `*.egg-info` and `.idea/` exist in the working tree (they are ignored).
- **P6.** Module name typo `avalanchepy/contants.py`. Renaming it is a public-API change.
