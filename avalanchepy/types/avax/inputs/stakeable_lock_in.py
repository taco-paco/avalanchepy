from typing import ClassVar, Tuple

from pydantic import BaseModel

from avalanchepy.types.avax.inputs.secp256k1_transfer_input import (
    Secp256k1TransferInput,
)
from avalanchepy.types.errors import DeserializationError
from avalanchepy.types.primitives.constants import TypeSymbols
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.seder import Codec, Seder


# Input spending a StakeableLockOut UTXO whose locktime has not passed yet.
# locktime must equal the UTXO's StakeableLockOut.locktime.
# https://github.com/ava-labs/avalanchejs/blob/995034f7cb64015f5d6b3c2b585e9a4f32ced63e/src/serializable/pvm/stakeableLockIn.ts # noqa: E501
# https://github.com/ava-labs/avalanchego/blob/0e994f68ab7e8b52e8c625d1fda6553e3455b400/vms/platformvm/utxo/verifier.go#L177 # noqa: E501
class StakeableLockIn(BaseModel, Seder):
    _type: ClassVar[TypeSymbols] = TypeSymbols.StakeableLockIn

    locktime: Long
    transferable_input: Secp256k1TransferInput

    @staticmethod
    def deserialize(data: bytes, codec: Codec) -> Tuple["StakeableLockIn", bytes]:
        (locktime, data) = Long.deserialize(data, codec)
        (transferable_input, data) = codec.unpack_prefix(data)
        if not isinstance(transferable_input, Secp256k1TransferInput):
            raise DeserializationError(f"Invalid StakeableLockIn inner input type: {transferable_input._type}")

        return StakeableLockIn(locktime=locktime, transferable_input=transferable_input), data

    def serialize(self, codec: Codec) -> bytes:
        data = self.locktime.serialize(codec)
        data += codec.pack_prefix(self.transferable_input)

        return data

    @property
    def amount(self) -> Long:
        return self.transferable_input.amount

    @property
    def address_indices(self):
        return self.transferable_input.address_indices
