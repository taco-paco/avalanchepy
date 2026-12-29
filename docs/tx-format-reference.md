# P-Chain transaction format reference

Compiled 2026-12-22 from three sources, cross-checked:
- **Go:** avalanchego `vms/platformvm/txs/` at `0e994f6` (v1.12.1+, Jan 2025, which **predates IDs 40–42**)
- **JS:** avalanchejs `src/serializable/pvm/` at `995034f` (Nov 2026, includes 40–42)
- **Docs:** https://build.avax.network/docs/rpcs/p-chain/txn-format

Where they disagree, Go > JS > Docs. All integers are **big-endian**.

## Wire primitives

| Name | Bytes | avalanchepy class | Notes |
|---|---|---|---|
| byte | 1 | `primitives.byte.Byte` | |
| short / u16 | 2 | `primitives.short.Short` | codec version only |
| int / u32 | 4 | `seder.Int` | |
| long / u64 | 8 | `primitives.long.Long` | |
| Id | 32 | `primitives.id.Id` | tx/asset/chain/subnet/validation IDs |
| Address | 20 | `primitives.address.Address` | |
| NodeId | 20 | `primitives.node_id.NodeId` | fixed 20B **except** in L1Validator / AddAutoRenewedValidatorTx, which use `Bytes` |
| `[]T` | 4 + Σ | `ListStruct[T]` | u32 count then elements |
| Bytes | 4 + n | **missing** | u32 length then raw bytes (JS `primitives/bytes.ts`) |
| String | 2 + n | **missing** | **u16** length then UTF-8 (JS `primitives/stringpr.ts`) |
| BlsPublicKey | 48 | **missing** | compressed G1 |
| BlsSignature | 96 | **missing** | compressed G2 |
| `<Iface>` | 4 + Σ | `codec.pack_prefix` | u32 type ID then body: used for Go interface fields |

## Codec type IDs (PVM, codec version 0)

Status: ✅ implemented · ⬜ missing · — not user-issuable (block-builder internal / deprecated). "Issuable" means it's still accepted by mainnet as of Helicon.

| ID | Hex | Type | Status | Issuable? |
|---|---|---|---|---|
| 0–4 | | *(skipped: Apricot blocks)* | | |
| 5 | 0x05 | secp256k1fx.TransferInput | ✅ `Secp256k1TransferInput` | |
| 6 | 0x06 | secp256k1fx.MintOutput | ⬜ (not used in P) | |
| 7 | 0x07 | secp256k1fx.TransferOutput | ✅ `Secp256k1TransferOutput` | |
| 8 | 0x08 | secp256k1fx.MintOperation | ⬜ (not used in P) | |
| 9 | 0x09 | secp256k1fx.Credential | ✅ `Credential` | |
| 10 | 0x0a | secp256k1fx.Input (**SubnetAuth / DisableAuth / Auth**) | ⬜ | |
| 11 | 0x0b | secp256k1fx.OutputOwners | ✅ `Secp256k1OutputOwners` | |
| 12 | 0x0c | AddValidatorTx | ⬜ | rejected since Durango (parse-only) |
| 13 | 0x0d | AddSubnetValidatorTx | ⬜ | yes (legacy subnets) |
| 14 | 0x0e | AddDelegatorTx | ⬜ | rejected since Durango (parse-only) |
| 15 | 0x0f | CreateChainTx | ⬜ | yes |
| 16 | 0x10 | CreateSubnetTx | ✅ `CreateSubnetTx` (serialization + signers; no builder) | yes |
| 17 | 0x11 | ImportTx | ✅ `ImportTx` (serialization + signers; no builder) | yes |
| 18 | 0x12 | ExportTx | ✅ `ExportTx` (serialization + signers; no builder) | yes |
| 19 | 0x13 | AdvanceTimeTx | ⬜ | — |
| 20 | 0x14 | RewardValidatorTx | ⬜ | — |
| 21 | 0x15 | StakeableLockIn | ✅ `StakeableLockIn` | |
| 22 | 0x16 | StakeableLockOut | ✅ `StakeableLockOut` | |
| 23 | 0x17 | RemoveSubnetValidatorTx | ⬜ | yes |
| 24 | 0x18 | TransformSubnetTx | ⬜ | disabled after Etna (parse-only) |
| 25 | 0x19 | AddPermissionlessValidatorTx | ⬜ | yes |
| 26 | 0x1a | AddPermissionlessDelegatorTx | ✅ | yes |
| 27 | 0x1b | signer.Empty | ⬜ | |
| 28 | 0x1c | signer.ProofOfPossession | ⬜ | |
| 29–32 | | *(skipped: Banff blocks)* | | |
| 33 | 0x21 | TransferSubnetOwnershipTx | ⬜ | yes |
| 34 | 0x22 | BaseTx | ✅ (`avax.BaseTx` registered directly; standalone serialization + signers; no builder) | yes |
| 35 | 0x23 | ConvertSubnetToL1Tx | ⬜ | yes (Etna) |
| 36 | 0x24 | RegisterL1ValidatorTx | ⬜ | yes (Etna) |
| 37 | 0x25 | SetL1ValidatorWeightTx | ✅ `SetL1ValidatorWeightTx` (serialization + signers; no builder) | yes (Etna) |
| 38 | 0x26 | IncreaseL1ValidatorBalanceTx | ✅ `IncreaseL1ValidatorBalanceTx` (serialization + signers; no builder) | yes (Etna) |
| 39 | 0x27 | DisableL1ValidatorTx | ⬜ | yes (Etna) |
| 40 | 0x28 | AddAutoRenewedValidatorTx | ⬜ | yes (Helicon, ACP-236) |
| 41 | 0x29 | SetAutoRenewedValidatorConfigTx | ⬜ | yes (Helicon) |
| 42 | 0x2a | RewardAutoRenewedValidatorTx | ⬜ | — (block-builder) |

The AVM (X-Chain) codec is different: 0 BaseTx, 1 CreateAssetTx, 2 OperationTx, 3 ImportTx, 4 ExportTx, 5–11 secp256k1fx, then nftfx. `AVM_CODEC` in this repo registers only what's needed to compare outputs during sorting.

## Shared structures

Notation: `→` means field order. `P(x)` means x is **prefix-packed** (u32 type ID + body). Everything else is direct.

| Structure | Layout | Status |
|---|---|---|
| avax.BaseTx | network_id u32 → blockchain_id Id → outputs []TransferableOutput → inputs []TransferableInput → memo Bytes (u32 len; **must be empty since Durango**) | ✅ (memo modeled as `ListStruct[Byte]`, which is wire-identical) |
| TransferableOutput | asset_id Id → P(output: TransferOutput \| StakeableLockOut) | ✅ |
| TransferableInput | tx_id Id → output_index u32 → asset_id Id → P(input: TransferInput \| StakeableLockIn) | ✅ |
| TransferOutput (7) | amount u64 → locktime u64 → threshold u32 → addresses []Address (sorted) | ✅ |
| OutputOwners (11) | locktime u64 → threshold u32 → addresses []Address (sorted) | ✅ |
| TransferInput (5) | amount u64 → sig_indices []u32 (sorted) | ✅ |
| Input (10) | sig_indices []u32 (sorted, unique) | ⬜ |
| StakeableLockOut (22) | locktime u64 → P(TransferOutput) | ✅ |
| StakeableLockIn (21) | locktime u64 → P(TransferInput) | ✅ |
| Validator | node_id NodeId(20) → start u64 → end u64 → weight u64 (44 B) | ✅ |
| SubnetValidator | Validator → subnet_id Id | ✅ |
| ProofOfPossession | public_key [48] → signature [96] (144 B, raw, no prefix) | ⬜ |
| Signer (28) | ProofOfPossession | ⬜ |
| SignerEmpty (27) | *(empty body)* | ⬜ |
| PChainOwner | threshold u32 → addresses []Address (**direct, no type ID, no locktime**) | ⬜ |
| L1Validator | node_id **Bytes** → weight u64 → balance u64 → signer ProofOfPossession (direct) → remaining_balance_owner PChainOwner → deactivation_owner PChainOwner | ⬜ |
| Credential (9) | signatures [][65] | ✅ |
| Signed tx | codec_version u16 → P(unsigned tx) → credentials []P(Credential) | ✅ `SignedTx` + `pack_codec_direct` |
| UTXO | codec_version u16 → tx_id Id → output_index u32 → asset_id Id → P(output) | ✅ `Utxo` (version stripped by `PClient.get_utxos`) |

## Unsigned tx layouts

Each starts with `base_tx` (the avax.BaseTx body above, **no** type prefix of its own). The tx's own type ID is written only by the outer `pack_prefix`.

### 34 BaseTx
`base_tx`. Simple AVAX transfer on P-Chain.

### 17 ImportTx
`base_tx → source_chain Id → ins []TransferableInput`

### 18 ExportTx
`base_tx → destination_chain Id → outs []TransferableOutput`

### 16 CreateSubnetTx
`base_tx → P(owner: OutputOwners)`

### 15 CreateChainTx
`base_tx → subnet_id Id → chain_name String(u16 len) → vm_id Id → fx_ids []Id → genesis_data Bytes → P(subnet_auth: Input)`

### 13 AddSubnetValidatorTx
`base_tx → SubnetValidator(Validator → subnet_id) → P(subnet_auth: Input)`

### 23 RemoveSubnetValidatorTx
`base_tx → node_id NodeId(20) → subnet_id Id → P(subnet_auth: Input)`

### 33 TransferSubnetOwnershipTx
`base_tx → subnet_id Id → P(subnet_auth: Input) → P(owner: OutputOwners)`. **Not on the docs page.** Use Go/JS. Note that auth comes *before* owner.

### 25 AddPermissionlessValidatorTx
`base_tx → SubnetValidator → P(signer: Signer|SignerEmpty) → stake []TransferableOutput → P(validator_rewards_owner: OutputOwners) → P(delegator_rewards_owner: OutputOwners) → delegation_shares u32`
(Primary network ⇒ `Signer` (148 B incl. prefix). Other subnets ⇒ `SignerEmpty` (4 B).)

### 26 AddPermissionlessDelegatorTx ✅
`base_tx → SubnetValidator → stake []TransferableOutput → P(delegator_rewards_owner: OutputOwners)`

### 12 AddValidatorTx (parse-only)
`base_tx → Validator → stake []TransferableOutput → P(rewards_owner) → shares u32`

### 14 AddDelegatorTx (parse-only)
`base_tx → Validator → stake []TransferableOutput → P(rewards_owner)`

### 24 TransformSubnetTx (parse-only)
`base_tx → subnet_id Id → asset_id Id → initial_supply u64 → maximum_supply u64 → min_consumption_rate u64 → max_consumption_rate u64 → min_validator_stake u64 → max_validator_stake u64 → min_stake_duration u32 → max_stake_duration u32 → min_delegation_fee u32 → min_delegator_stake u64 → max_validator_weight_factor byte → uptime_requirement u32 → P(subnet_auth: Input)`

### 35 ConvertSubnetToL1Tx
`base_tx → subnet_id Id → chain_id Id → address Bytes → validators []L1Validator → P(subnet_auth: Input)`

### 36 RegisterL1ValidatorTx
`base_tx → balance u64 → signer BlsSignature[96] (raw, NOT a PoP) → message Bytes (warp message)`

### 37 SetL1ValidatorWeightTx
`base_tx → message Bytes (warp message)`

### 38 IncreaseL1ValidatorBalanceTx
`base_tx → validation_id Id → balance u64`

### 39 DisableL1ValidatorTx
`base_tx → validation_id Id → P(disable_auth: Input)`

### 40 AddAutoRenewedValidatorTx (Helicon / ACP-236)
`base_tx → node_id **Bytes** → P(signer: Signer, must be non-empty) → stake []TransferableOutput → P(validator_rewards_owner) → P(delegator_rewards_owner) → P(validator_authority: OutputOwners) → delegation_shares u32 → auto_compound_reward_shares u32 (0..1_000_000) → period u64 (seconds, >0)`

### 41 SetAutoRenewedValidatorConfigTx (Helicon)
`base_tx → tx_id Id → P(auth: Input) → auto_compound_reward_shares u32 → period u64 (0 = exit)`

### 19 / 20 / 42 (block-builder only)
- AdvanceTimeTx: `time u64`
- RewardValidatorTx: `tx_id Id`
- RewardAutoRenewedValidatorTx: `tx_id Id → timestamp u64`

These have no BaseTx and no credentials. Implement them only for parsing blocks.

## Credentials / signers per tx

`credentials[i]` signs `base_tx.inputs[i]`. **ImportTx:** credentials for `base_tx.inputs` come first, then one per imported `ins[j]`. Go `wallet/chain/p/signer/visitor.go: ImportTx` does this. The imported UTXOs' owners must be fetched from the **source** chain's shared-memory UTXOs (`platform.getUTXOs` with `sourceChain`). avalanchejs `ImportTx.getSigIndices` returns only `ins`, because its builder leaves base inputs empty when the import covers the fee. Txs with a `P(Input)` auth field get **one extra credential, last**, whose signers are `owner.addresses[sig_indices]`. The owner is the subnet owner (SubnetAuth), the L1 validator's deactivation owner (DisableAuth), or `validator_authority` (Auth). The signer must look that owner up from chain state (`platform.getSubnet` / validator info). It is not in the tx.

## Spec caveats (docs page vs code)

From the 2026-12 fetch of the docs page:
- `TransferSubnetOwnershipTx` (33) has **no section** on the page.
- BaseTx memo is shown as `[256]byte`. On the wire it's a length-prefixed Bytes, and it must be empty post-Durango.
- TransformSubnetTx lists several fields as "short (4)". They're u32.
- `codec_id` is shown as uint32 in some protos. It's u16 on the wire.
- RegisterL1ValidatorTx `signer` is a 96-byte BLS signature, not a PoP.
- The page doesn't define L1Validator, PChainOwner, Verifiable, TransferIn/TransferOut. Use the JS/Go definitions above.
- Section order ≠ ID order (Disable 0x27 is listed before Increase 0x26).
- The page says tx ID = sha256(signed tx bytes). That includes the 2-byte codec version (confirmed in Go `txs/tx.go: SetBytes`).
- The page has no checksum or fee info. Fees are dynamic since Etna (see `known-issues.md`).
