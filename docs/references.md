# References

## Specs

- P-Chain tx format: https://build.avax.network/docs/rpcs/p-chain/txn-format. This was the original source for this repo. It covers all issuable txs incl. Etna L1 and Helicon auto-renewed, **except TransferSubnetOwnershipTx**. Caveats are in `tx-format-reference.md`.
- Crypto primitives (addresses, secp256k1 recoverable sigs): https://build.avax.network/docs/rpcs/other/standards/cryptographic-primitives
- P-Chain RPC API: https://build.avax.network/docs/rpcs/p-chain
- ACP-77 (Etna, L1s / subnet conversion), ACP-103 (P-Chain dynamic fees), ACP-236 (auto-renewed staking, Helicon): https://build.avax.network/docs/acps

## Local reference repos

Root: `~/Documents/projects/blockchain/avalanche/`

| Repo | State (2026-12-22) | Notes |
|---|---|---|
| `avalanchejs` | `995034f`, Nov 2026, has `node_modules` | **Primary porting source.** Up to date, incl. IDs 40–42 |
| `avalanchego` | `0e994f6`, v1.12.1+, Jan 2025 | Consensus truth, but **stale**: no Helicon (40–42). `git pull` before relying on it for new types |

### avalanchejs map

| What | Path |
|---|---|
| PVM codec (ID table) | `src/serializable/pvm/codec.ts` |
| PVM tx classes | `src/serializable/pvm/*.ts` (`toBytes`/`fromBytes` = field order) |
| L1Validator, PChainOwner | `src/serializable/fxs/pvm/` |
| secp256k1fx (Input, OutputOwners, ...) | `src/serializable/fxs/secp256k1/` |
| avax BaseTx, Transferable*, Utxo, SignedTx | `src/serializable/avax/` |
| primitives (Bytes, Stringpr, BigIntPr, ...) | `src/serializable/primitives/` |
| Warp message types | `src/serializable/pvm/warp/` |
| **Byte-vector fixtures** | `src/fixtures/pvm.ts`, `avax.ts`, `secp256k1.ts`, `primitives.ts`, `common.ts` |
| Etna builder (dynamic fee) | `src/vms/pvm/etna-builder/builder.ts`, `spend.ts`, `spend-reducers/` |
| Fee complexity/calculator | `src/vms/pvm/txs/fee/complexity.ts`, `calculator.ts`, `constants.ts` |
| Legacy (pre-Etna) spend fns: what we ported | `src/vms/pvm/utxoCalculationFns/`, `src/vms/utils/calculateSpend/` |
| Signing digest | `src/vms/common/unsignedTx.ts` (`sha256(this.toBytes())`) |
| RPC client | `src/vms/pvm/api.ts` |

### avalanchego map

| What | Path |
|---|---|
| PVM codec registration | `vms/platformvm/txs/codec.go` |
| Tx structs (`serialize:"true"` order) | `vms/platformvm/txs/*_tx.go` |
| Tx ID / signed bytes | `vms/platformvm/txs/tx.go` (`Initialize`, `SetBytes`) |
| Wallet builder | `wallet/chain/p/builder/builder.go` |
| Wallet signer (credential order per tx) | `wallet/chain/p/signer/visitor.go` |
| Fee complexity | `vms/platformvm/txs/fee/` |
| Go JSON test vectors | `vms/platformvm/txs/*_test.json` (L1 txs) |
| Primitive codec | `codec/linearcodec/`, `codec/reflectcodec/` |

## Dumping test vectors from avalanchejs fixtures

This runs vitest from the avalanchejs dir but keeps the test file **outside** both repos (in a scratch dir), so neither repo is modified. Verified 2026-12-22 (node 20.20.2).

```ts
// <scratch>/vec/dump.test.ts
import { test } from 'vitest';
import * as pvm from '/Users/edwinpaco/Documents/projects/blockchain/avalanche/avalanchejs/src/fixtures/pvm';
test('dump', () => {
  for (const name of ['importTxBytes', 'exportTxBytes', 'addPermissionlessValidatorTxBytes' /* ... */]) {
    console.log(name, Buffer.from((pvm as any)[name]()).toString('hex'));
  }
});
```

```sh
cd ~/Documents/projects/blockchain/avalanche/avalanchejs
npx vitest run --root <scratch>/vec        # --root must NOT be "/" (EPERM on /var)
```

The fixture bytes are the **unprefixed** tx body (no codec version, no type ID). That matches how `TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW` is used. Fixture names follow `<camelName>TxBytes()`, plus `l1ValidatorBytes`, `pChainOwnerBytes`, `signerBytes`, `proofOfPossessionBytes`, `stakeableLockInBytes`, and so on.

**Beware:** fixtures reuse dummy values (e.g. network ID 13, repeated IDs). They prove byte layout only. For semantic/end-to-end checks, take a real tx from Fuji (`platform.getTx` with `encoding: hex`) and round-trip it.
