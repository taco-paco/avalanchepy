# avalanchepy

Python library for Avalanche **P-Chain** binary tx serialization, UTXO spend calculation and JSON-RPC issuance.
End to end (with a builder) it supports one unsigned tx type: `AddPermissionlessDelegatorTx` (codec ID 26). Serialization + signer extraction only: `ExportTx` (18). Per-type status is in `docs/tx-format-reference.md`.
The long-term goal is to cover all user-issuable P-Chain txs. See `docs/roadmap-notes.md`.

## Ground rules

- **NEVER write or modify files through the shell.** No heredocs, `cat >`/`>>`, `echo >`, `sed -i`, `python -c`/inline scripts, `tee`, or similar. Every file change must go through the **Edit/Write tools**, so it shows up as an explicit write request the user can review. Bash is only for reading, running tests, and git.
- **Do not change code without an agreed plan.** The repo is in a planning phase. Edits to `avalanchepy/` or `tests/` need explicit go-ahead from the user. Docs (`CLAUDE.md`, `docs/`) are fine.
- **Byte-exactness is the whole job.** Every serializer must round-trip a reference vector: `deserialize(bytes) → obj → serialize(obj) == bytes`. Never "fix" a test vector to match the code.
- **Reference order of trust:** avalanchego Go source (consensus truth) > avalanchejs (`src/serializable/**`, fixtures) > the docs page. The docs page has known typos (see `docs/tx-format-reference.md` §Spec caveats).
- When porting logic, leave a pinned-commit permalink comment (existing style: `# based on https://github.com/ava-labs/avalanchejs/blob/<sha>/...`).

## Commands

Use a Python ≥ 3.11 environment of your choice. `pyproject.toml` doesn't declare every runtime dependency yet (see `docs/known-issues.md` P1/P3), so install them explicitly:

```sh
pip install pydantic requests bech32==1.2.0 base58==2.1.1 pytest pytest-mock ruff==0.17.8
python -m pytest -q -p no:cacheprovider                                          # full suite
python -m pytest -q tests/types/avax/test_add_permissionless_delegator_tx.py     # single file
```

For Claude: use the developer's existing Python environment, and never create a venv. Don't install or upgrade packages in it without asking. If something is missing or incompatible, stop and report. Machine-specific setup (which env to use) belongs in an untracked `CLAUDE.local.md` or in memory, not in this file.

- `pydantic` (v2) is imported everywhere but **missing from `pyproject.toml`**. `secp256k1` is declared but never imported, because signing happens outside this lib.
- Python ≥ 3.11.
- **Lint/format: ruff** (pinned `0.17.8`; config in `pyproject.toml`: line length 120, rules `E,F,W,I,B,RUF100`). There are no pre-commit hooks. CI (`.github/workflows/lint.yml`) fails on any violation, so run both before committing:
  ```sh
  ruff check .              # lint   (ruff check --fix . to auto-fix)
  ruff format --check .     # format (ruff format . to apply)
  ```
  For Claude: don't run `ruff format .` or `--fix`. Show the diff (`--diff`) and apply it with the Edit tool (see the no-shell-writes rule).
- `# fmt: off` / `# fmt: on` / `# fmt: skip` around byte-array test vectors are **intentional**. Without them ruff puts one byte per line. Keep them on new vectors too. `# noqa: E501` is only for long hex-string literals. Ruff already skips comment lines that end in a URL.
- Generating new byte vectors from avalanchejs fixtures: see `docs/references.md` §Dumping test vectors.

## Architecture (short; full version in `docs/architecture.md`)

```
avalanchepy/
  types/
    seder.py          Serializable/Deserializable/Seder bases, Codec (typeID registry), Int (u32), unpack()
    codecs.py         PVM_CODEC / AVM_CODEC: list index == wire type ID; DEFAULT_CODEC_VERSION = Short(0)
    utils.py          pack_codec[_direct] / unpack_codec[_direct]: add/strip the 2-byte codec version
    signable.py       Signable.extract_signers: input → owner addresses (for building credentials)
    primitives/       Byte, Short(u16), Long(u64), Id(32B), Address(20B), NodeId(20B), ListStruct[T], TypeSymbols
    avax/             BaseTx, Transferable{Input,Output}, outputs/*, inputs/*, Utxo, UtxoId,
                      Validator, SubnetValidator, Credential, SignedTx, AddPermissionlessDelegatorTx
  transaction_builder/  TransactionBuilder.spend() (reducer pipeline) + build_add_permissionless_delegator_tx
  clients/            PClient (getUTXOs, issueTx, getTxStatus, getTimestamp), InfoClient, XClient
  json_provider/      minimal JSON-RPC over requests
  contants.py         (sic) PRIMARY_NETWORK_ID, RpcPath
```

Every wire type is `class X(BaseModel, Seder)` with `_type: ClassVar[TypeSymbols]`, a `@staticmethod deserialize(data, codec) -> (obj, rest)` and `serialize(codec) -> bytes`. Fields are serialized **in declaration order, by hand**. Nothing is reflective.

Two ways to embed a child:
- **Direct**, with `child.serialize(codec)`, when the Go field is a concrete struct (BaseTx, Validator, Id, ...).
- **Prefixed**, with `codec.pack_prefix(child)` / `codec.unpack_prefix(data)`, when the Go field is an **interface** (`verify.State`, `fx.Owner`, `verify.Verifiable`, `signer.Signer`, input/output inside Transferable*). This writes a u32 type ID first. The child's `_type` must be registered in `PVM_CODEC`.
- Lists use `ListStruct[T].serialize` (u32 len + direct elems) or `.pack_list` (u32 len + prefixed elems). Deserialize with `deserialize_list(T, ...)`, or `deserialize_list(Codec, ...)` for prefixed elems.

## Adding a new tx type (checklist)

1. Read the layout in `docs/tx-format-reference.md`, then confirm it against avalanchejs `src/serializable/pvm/<tx>.ts` (`toBytes`/`fromBytes`) and the Go struct (`serialize:"true"` field order).
2. Add any missing helper types first (e.g. `secp256k1fx.Input` = SubnetAuth (ID 10), `Signer`/`SignerEmpty` (28/27), `Bytes`, `String`, `PChainOwner`, `L1Validator`).
3. Create `avalanchepy/types/avax/<snake_name>.py`. Set `_type` to the matching `TypeSymbols` member, and implement `serialize`, `deserialize` and `get_signers` if signable.
4. Register the class **at its exact index** in `PVM_CODEC` (`types/codecs.py`). Update the gap padding comments.
5. Test: dump the avalanchejs fixture bytes, then assert a direct round-trip, a `pack_prefix` round-trip with `[0,0,0,<id>]`, and a `pack_codec`/`unpack_codec` round-trip. Mirror `tests/types/avax/test_add_permissionless_delegator_tx.py`.
6. Builder method (if user-issuable): mirror avalanchejs `vms/pvm/etna-builder/builder.ts` / avalanchego `wallet/chain/p/builder/builder.go`. Fees are **dynamic** post-Etna, so see `docs/known-issues.md`.

## Gotchas

- `TypeSymbols` members such as `X = ("pvm.X",)` have trailing-comma tuples. With the `str` mixin they still resolve to the string `"pvm.X"`. Don't "fix" this casually.
- The codec registry is keyed by `_type`, so **one class per symbol per codec**. `TransferableOutput`/`TransferableInput` reuse the `TransferOutput`/`TransferInput` symbols. This is harmless only because they are never prefix-packed.
- `avax.BaseTx` is registered directly as PVM ID 34 (avalanchejs wraps it in `pvm.BaseTx`). The bytes are identical.
- Unsigned bytes to sign = `codec_version(2) ‖ type_id(4) ‖ tx_body`, i.e. `pack_codec(PVM_CODEC, tx)`. Signature = 65-byte recoverable secp256k1 over `sha256(unsigned bytes)`. One `Credential` per input in input order, then auth credentials (SubnetAuth/DisableAuth/Auth) **last**.
- `issue_tx` sends `0x` + hex(`signed_bytes ‖ sha256(signed_bytes)[-4:]`) (avalanchego "hex" encoding requires that checksum).
- Open bugs and gaps (notably the hardcoded static fee, B5) are tracked in `docs/known-issues.md`. Read it before touching the builder.

## Docs index

- `docs/architecture.md`: serialization model, signing/ID flow, spend pipeline in depth
- `docs/tx-format-reference.md`: **every** PVM codec ID + byte layout + implementation status
- `docs/references.md`: spec URLs, local reference repos, file maps, vector-dumping recipe
- `docs/known-issues.md`: bugs and gaps found during review (not yet fixed)
- `docs/roadmap-notes.md`: raw inputs for the coverage plan (to be turned into a plan together)
