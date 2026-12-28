from typing import ClassVar, List, Tuple

from pydantic import BaseModel

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.utxo import Utxo
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.constants import TypeSymbols
from avalanchepy.types.primitives.id import Id
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.seder import Codec, Seder
from avalanchepy.types.signable import Signable


# Tops up an L1 validator's balance, which pays its continuous P-Chain fee (Etna, ACP-77). Anyone may send it:
# no authorization beyond spending the inputs. Rule (not checked here): balance <= AVAX in - AVAX out - fee.
# https://github.com/ava-labs/avalanchejs/blob/995034f7cb64015f5d6b3c2b585e9a4f32ced63e/src/serializable/pvm/increaseL1ValidatorBalanceTx.ts
# https://github.com/ava-labs/avalanchego/blob/0e994f68ab7e8b52e8c625d1fda6553e3455b400/vms/platformvm/txs/increase_l1_validator_balance_tx.go
class IncreaseL1ValidatorBalanceTx(BaseModel, Seder, Signable):
    _type: ClassVar[TypeSymbols] = TypeSymbols.IncreaseL1ValidatorBalanceTx

    base_tx: BaseTx
    validation_id: Id
    balance: Long

    @staticmethod
    def deserialize(data: bytes, codec: Codec) -> Tuple["IncreaseL1ValidatorBalanceTx", bytes]:
        (base_tx, data) = BaseTx.deserialize(data, codec)
        (validation_id, data) = Id.deserialize(data, codec)
        (balance, data) = Long.deserialize(data, codec)

        tx = IncreaseL1ValidatorBalanceTx(base_tx=base_tx, validation_id=validation_id, balance=balance)
        return tx, data

    def serialize(self, codec: Codec) -> bytes:
        data = self.base_tx.serialize(codec)
        data += self.validation_id.serialize(codec)
        data += self.balance.serialize(codec)

        return data

    def get_signers(self, input_utxos: List[Utxo]) -> List[List[Address]]:
        # Only base_tx.inputs are spent; there is no auth credential.
        return Signable.extract_signers(input_utxos, self.base_tx.inputs.list)
