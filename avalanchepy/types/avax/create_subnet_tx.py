from typing import ClassVar, List, Tuple

from pydantic import BaseModel

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.outputs.secp256k1_output_owners import Secp256k1OutputOwners
from avalanchepy.types.avax.utxo import Utxo
from avalanchepy.types.errors import DeserializationError
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.constants import TypeSymbols
from avalanchepy.types.seder import Codec, Seder
from avalanchepy.types.signable import Signable


# Creates a new subnet. `owner` controls it: later subnet txs (AddSubnetValidator, CreateChain, ...) must be
# authorized by `owner`'s addresses via a SubnetAuth credential. The new subnet's ID is this tx's ID.
# https://github.com/ava-labs/avalanchejs/blob/995034f7cb64015f5d6b3c2b585e9a4f32ced63e/src/serializable/pvm/createSubnetTx.ts
# https://github.com/ava-labs/avalanchego/blob/0e994f68ab7e8b52e8c625d1fda6553e3455b400/vms/platformvm/txs/create_subnet_tx.go
class CreateSubnetTx(BaseModel, Seder, Signable):
    _type: ClassVar[TypeSymbols] = TypeSymbols.CreateSubnetTx

    base_tx: BaseTx
    # Go `fx.Owner` interface field, so it is type-ID prefixed on the wire.
    owner: Secp256k1OutputOwners

    @staticmethod
    def deserialize(data: bytes, codec: Codec) -> Tuple["CreateSubnetTx", bytes]:
        (base_tx, data) = BaseTx.deserialize(data, codec)
        (owner, data) = codec.unpack_prefix(data)
        if not isinstance(owner, Secp256k1OutputOwners):
            raise DeserializationError(f"Invalid CreateSubnetTx owner type: {owner._type}")

        return CreateSubnetTx(base_tx=base_tx, owner=owner), data

    def serialize(self, codec: Codec) -> bytes:
        data = self.base_tx.serialize(codec)
        data += codec.pack_prefix(self.owner)

        return data

    def get_signers(self, input_utxos: List[Utxo]) -> List[List[Address]]:
        # Only base_tx.inputs are spent; the owner needs no signature to be set.
        return Signable.extract_signers(input_utxos, self.base_tx.inputs.list)
