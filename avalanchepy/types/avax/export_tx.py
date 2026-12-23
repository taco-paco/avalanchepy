from typing import ClassVar, List, Tuple

from pydantic import BaseModel

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.outputs.transferable_output import TransferableOutput
from avalanchepy.types.avax.utxo import Utxo
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.constants import TypeSymbols
from avalanchepy.types.primitives.id import Id
from avalanchepy.types.primitives.list_struct import ListStruct, deserialize_list
from avalanchepy.types.seder import Codec, Seder
from avalanchepy.types.signable import Signable


# Moves funds from the P-Chain to another chain's shared memory (X or C); the destination chain must then import them.
# https://github.com/ava-labs/avalanchejs/blob/995034f7cb64015f5d6b3c2b585e9a4f32ced63e/src/serializable/pvm/exportTx.ts
# https://github.com/ava-labs/avalanchego/blob/0e994f68ab7e8b52e8c625d1fda6553e3455b400/vms/platformvm/txs/export_tx.go
class ExportTx(BaseModel, Seder, Signable):
    _type: ClassVar[TypeSymbols] = TypeSymbols.PvmExportTx

    base_tx: BaseTx
    destination_chain: Id
    exported_outputs: ListStruct[TransferableOutput]

    @staticmethod
    def deserialize(data: bytes, codec: Codec) -> Tuple["ExportTx", bytes]:
        (base_tx, data) = BaseTx.deserialize(data, codec)
        (destination_chain, data) = Id.deserialize(data, codec)
        (exported_outputs, data) = deserialize_list(TransferableOutput, data, codec)

        tx = ExportTx(base_tx=base_tx, destination_chain=destination_chain, exported_outputs=exported_outputs)
        return tx, data

    def serialize(self, codec: Codec) -> bytes:
        data = self.base_tx.serialize(codec)
        data += self.destination_chain.serialize(codec)
        data += self.exported_outputs.serialize(codec)

        return data

    def get_signers(self, input_utxos: List[Utxo]) -> List[List[Address]]:
        # Only base_tx.inputs are spent; exported outputs need no signatures.
        return Signable.extract_signers(input_utxos, self.base_tx.inputs.list)
