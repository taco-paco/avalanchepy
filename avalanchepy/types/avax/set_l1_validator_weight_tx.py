from typing import ClassVar, List, Tuple

from pydantic import BaseModel

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.utxo import Utxo
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.byte import Byte
from avalanchepy.types.primitives.constants import TypeSymbols
from avalanchepy.types.primitives.list_struct import ListStruct, deserialize_list
from avalanchepy.types.seder import Codec, Seder
from avalanchepy.types.signable import Signable


# Changes an L1 validator's weight (weight 0 removes it) (Etna, ACP-77). Authorization is the signed Warp message
# from the L1's validator manager, not a credential, so anyone holding the message may send it.
# https://github.com/ava-labs/avalanchejs/blob/995034f7cb64015f5d6b3c2b585e9a4f32ced63e/src/serializable/pvm/setL1ValidatorWeightTx.ts
# https://github.com/ava-labs/avalanchego/blob/0e994f68ab7e8b52e8c625d1fda6553e3455b400/vms/platformvm/txs/set_l1_validator_weight_tx.go
class SetL1ValidatorWeightTx(BaseModel, Seder, Signable):
    _type: ClassVar[TypeSymbols] = TypeSymbols.SetL1ValidatorWeightTx

    base_tx: BaseTx
    # Signed Warp message (AddressedCall payload with SetL1ValidatorWeight). Go `[]byte`: u32 length + raw bytes,
    # which is wire-identical to ListStruct[Byte] (same as BaseTx.memo).
    message: ListStruct[Byte]

    @staticmethod
    def deserialize(data: bytes, codec: Codec) -> Tuple["SetL1ValidatorWeightTx", bytes]:
        (base_tx, data) = BaseTx.deserialize(data, codec)
        (message, data) = deserialize_list(Byte, data, codec)

        return SetL1ValidatorWeightTx(base_tx=base_tx, message=message), data

    def serialize(self, codec: Codec) -> bytes:
        data = self.base_tx.serialize(codec)
        data += self.message.serialize(codec)

        return data

    def get_signers(self, input_utxos: List[Utxo]) -> List[List[Address]]:
        # Only base_tx.inputs are spent; the Warp message carries the authorization.
        return Signable.extract_signers(input_utxos, self.base_tx.inputs.list)
