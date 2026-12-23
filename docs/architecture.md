# Architecture

## 1. Serialization model (`avalanchepy/types/`)

avalanchepy is a hand-written port of avalanchejs's `src/serializable/` layer. It mirrors avalanchego's `linearcodec`:

- **Field order = declaration order.** It is serialized manually in each class's `serialize`, and parsed in the same order in `deserialize`.
- **Concrete-typed fields** are written directly.
- **Interface-typed fields** (Go `interface{}` fields such as `verify.State`, `fx.Owner`, `verify.Verifiable`, `signer.Signer`) are written as `u32 type_id ‖ body`, where `type_id` is the type's registration index in the codec.

### Core classes (`types/seder.py`)

```python
class Seder(Serializable, Deserializable)   # marker base; _type: ClassVar[TypeSymbols]
class Codec(Seder):
    type_id_to_type: List[Optional[Type]]     # index == wire type ID
    type_to_type_id: Dict[str, int]           # built from each class's _type.value
    pack_prefix(obj)   -> u32(type_id(obj._type)) + obj.serialize(codec)
    unpack_prefix(buf) -> (type_id_to_type[u32].deserialize(rest), rest')
    deserialize(...)   -> unpack_prefix       # lets Codec itself be passed as an element type
class Int(BaseModel, Seder)                   # u32 (lives here to avoid import cycles)
```

`deserialize` is a `@staticmethod` returning `(obj, remaining_bytes)`. This is a parser-combinator style. Callers thread `data` through each field.

### Lists (`primitives/list_struct.py`)

`ListStruct[T]` is a pydantic generic wrapping `list`:
- `.serialize(codec)` gives `u32 len ‖ elem.serialize()...` for concrete elements.
- `.pack_list(codec)` gives `u32 len ‖ codec.pack_prefix(elem)...` for interface elements, e.g. `SignedTx.credentials`.
- `deserialize_list(T, data, codec)` calls `T.deserialize` per element. Passing `Codec` as `T` makes each element prefix-unpacked.
- `deserialize_list` uses `model_construct` and skips validation.

### Codec version wrapper (`types/utils.py`)

| fn | output |
|---|---|
| `pack_codec(codec, tx)` | `u16(0) ‖ pack_prefix(tx)`. This is the **unsigned tx bytes** (what gets hashed and signed) |
| `pack_codec_direct(codec, signed_tx)` | `u16(0) ‖ signed_tx.serialize()`. These are the **signed tx bytes** (SignedTx itself prefix-packs the unsigned tx) |
| `unpack_codec[_direct]` | inverse, and checks that the version is 0 |

### Registry (`types/codecs.py`)

`PVM_CODEC` is a positional list. `None` fills unregistered IDs. To add a type, replace the right `None` slot, keep the comment ranges accurate, and make sure the class's `_type` symbol is **unique within that codec**. `AVM_CODEC` exists only so `compare_transferable_outputs` can serialize non-PVM outputs for sorting.

### Pydantic usage

Every wire type is also a pydantic `BaseModel`. That gives field validation (byte lengths, int ranges) and `model_serializer` hooks for JSON-ish output (`Id` → base58check, `Address` → `P-fuji1...`, `Long` → str). `Address`/`NodeId` set `ConfigDict(ignored_types=(Seder,))`.

## 2. Tx lifecycle

```
PClient.get_utxos(addrs) ──► [Utxo]                     (strip "0x" + 2-byte codec version, Utxo.deserialize)
        │
TransactionBuilder(Context).build_add_permissionless_delegator_tx(delegator, utxos, subnet_validator, rewards_owner, SpendOptions)
        │   └─ spend(): reducer pipeline (below) → inputs, stake_outputs, change_outputs
        ▼
unsigned tx ──pack_codec(PVM_CODEC, tx)──► unsigned bytes ──sha256──► digest ──(external signer)──► 65B sigs
        │
tx.get_signers(utxos) ──► List[List[Address]]  (per input, which owner addresses must sign, in sig-index order)
        ▼
SignedTx(tx, ListStruct[Credential]) ──PClient.issue_tx──► pack_codec_direct + 4-byte sha256 checksum → hex → platform.issueTx
```

Signing is **out of scope**: the consumer (originally Twinstake's API) signs digests with its own key management. `secp256k1` in pyproject is vestigial.

`Context` holds `avax_asset_id`, `network_id`, `p_blockchain_id`. The caller fetches them via `InfoClient`/`XClient`, or hardcodes them.

## 3. Spend pipeline (`transaction_builder/`)

A port of avalanchejs's **pre-Etna** `vms/utils/calculateSpend` + `vms/pvm/utxoCalculationFns`. The Etna builder in avalanchejs (`vms/pvm/etna-builder/spend.ts`) is a different design with dynamic fees.

`spend(utxos, from_addresses, amounts_to_burn, amounts_to_stake, options)` folds these over `(UtxoCalculationState, UtxoCalculationResult)`:

1. `use_spendable_locked_utxo`: `StakeableLockOut` UTXOs whose locktime is still in the future can only be **staked**. Each creates a `StakeableLockIn` input (carrying the UTXO's locktime), a locked stake output, and locked change for any excess.
2. `use_unlocked_utxo`: `TransferOutput` UTXOs (and `StakeableLockOut` whose lock expired, i.e. `locktime <= min_issuance_time`) are spent with a plain `TransferInput`. They pay the burn first, then the stake. Stake/change outputs go to `from_addresses[0]` with threshold 1.
3. `use_consolidate_output`: merges outputs with the same asset + owners (+ locktime).
4. `verify`: raises `InsufficientFundsError` if any burn/stake amount remains.
5. `post_processing`: sorts inputs by `UtxoId`, and outputs by `(asset_id, serialized bytes)`. Avalanche requires canonical ordering.

`SpendOptions`: `min_issuance_time` (unix s), `change_addresses`, `threshold`, `memo`, `locktime`. **`change_addresses`/`threshold`/`locktime` are currently ignored.**

## 4. Clients (`clients/`, `json_provider/`)

`JsonProvider.call_method(ResultModel, method, params_model)` POSTs JSON-RPC 2.0 and validates the result into a pydantic model (`models/*`). Errors are layered: `JsonRpcError` → `ServerError`, `ResponseValidationError` → `FormatError`, transport → `ClientError`.

| Client | Path | Methods |
|---|---|---|
| `PClient` | `/ext/bc/P` | `platform.getUTXOs` (single page, no pagination), `getTimestamp`, `issueTx`, `getTxStatus` |
| `InfoClient` | `/ext/info` | `info.getNodeID`, `getNetworkID`, `getBlockchainID` |
| `XClient` | `/ext/bc/X` | `avm.getAssetDescription` |

New tx types will likely need: `platform.getFeeState`, `platform.getFeeConfig` (dynamic fees), `platform.getSubnet` (subnet owner for SubnetAuth), `platform.getL1Validator`, `platform.getCurrentValidators`.

## 5. Tests (`tests/`)

- `tests/conftest.py`: raw byte vectors. `TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW` is avalanchejs `fixtures/pvm.ts: addPermissionlessDelegatorTxBytes()`.
- `tests/transaction_builder/conftest.py`: factory helpers (`get_utxo`, `get_transferable_output`, `get_stakeable_locked_output`, `TEST_CONTEXT`).
- Client tests mock `requests.post` via `pytest-mock`. No network access.
- Round-trip pattern: deserialize vector → assert no leftover → re-serialize == vector, plus prefix and codec-version variants.
