from typing import ClassVar, List, Tuple

from pydantic import BaseModel

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.inputs.transferable_input import TransferableInput
from avalanchepy.types.avax.utxo import Utxo
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.constants import TypeSymbols
from avalanchepy.types.primitives.id import Id
from avalanchepy.types.primitives.list_struct import ListStruct, deserialize_list
from avalanchepy.types.seder import Codec, Seder
from avalanchepy.types.signable import Signable


# Moves funds into the P-Chain from another chain's shared memory (X or C), where an ExportTx left them.
# https://github.com/ava-labs/avalanchejs/blob/995034f7cb64015f5d6b3c2b585e9a4f32ced63e/src/serializable/pvm/importTx.ts
# https://github.com/ava-labs/avalanchego/blob/0e994f68ab7e8b52e8c625d1fda6553e3455b400/vms/platformvm/txs/import_tx.go
class ImportTx(BaseModel, Seder, Signable):
    _type: ClassVar[TypeSymbols] = TypeSymbols.PvmImportTx

    base_tx: BaseTx
    source_chain: Id
    imported_inputs: ListStruct[TransferableInput]

    @staticmethod
    def deserialize(data: bytes, codec: Codec) -> Tuple["ImportTx", bytes]:
        (base_tx, data) = BaseTx.deserialize(data, codec)
        (source_chain, data) = Id.deserialize(data, codec)
        (imported_inputs, data) = deserialize_list(TransferableInput, data, codec)

        tx = ImportTx(base_tx=base_tx, source_chain=source_chain, imported_inputs=imported_inputs)
        return tx, data

    def serialize(self, codec: Codec) -> bytes:
        data = self.base_tx.serialize(codec)
        data += self.source_chain.serialize(codec)
        data += self.imported_inputs.serialize(codec)

        return data

    def get_signers(self, input_utxos: List[Utxo]) -> List[List[Address]]:
        # Credentials cover base_tx.inputs first, then imported_inputs, in that order:
        # https://github.com/ava-labs/avalanchego/blob/0e994f68ab7e8b52e8c625d1fda6553e3455b400/wallet/chain/p/signer/visitor.go#L104
        # input_utxos must therefore also contain the source chain's shared-memory UTXOs being imported
        # (platform.getUTXOs with sourceChain set).
        return Signable.extract_signers(input_utxos, self.base_tx.inputs.list) + Signable.extract_signers(
            input_utxos, self.imported_inputs.list
        )
