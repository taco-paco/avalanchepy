from typing import List

from avalanchepy.contants import PRIMARY_NETWORK_ID
from avalanchepy.types.avax.add_permissionless_delegator_tx import (
    AddPermissionlessDelegatorTx,
)
from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.inputs.secp256k1_transfer_input import (
    Secp256k1TransferInput,
)
from avalanchepy.types.avax.inputs.stakeable_lock_in import StakeableLockIn
from avalanchepy.types.avax.inputs.transferable_input import TransferableInput
from avalanchepy.types.avax.outputs.secp256k1_output_owners import Secp256k1OutputOwners
from avalanchepy.types.avax.outputs.secp256k1_transfer_output import (
    Secp256k1TransferOutput,
)
from avalanchepy.types.avax.outputs.stakeable_lock_out import StakeableLockOut
from avalanchepy.types.avax.outputs.transferable_output import TransferableOutput
from avalanchepy.types.avax.subnet_validator import SubnetValidator
from avalanchepy.types.avax.utxo import Utxo
from avalanchepy.types.avax.utxoid import UtxoId
from avalanchepy.types.avax.validator import Validator
from avalanchepy.types.codecs import DEFAULT_CODEC_VERSION, PVM_CODEC
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.byte import Byte
from avalanchepy.types.primitives.id import Id
from avalanchepy.types.primitives.list_struct import ListStruct
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.primitives.node_id import NodeId
from avalanchepy.types.seder import Int
from avalanchepy.types.utils import pack_codec, unpack_codec
from tests.conftest import TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW


def test_add_permissionless_delegator_tx():
    (tx, leftover) = AddPermissionlessDelegatorTx.deserialize(TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW, PVM_CODEC)
    assert len(leftover) == 0
    assert tx.serialize(PVM_CODEC) == TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW

    data = bytes([0, 0, 0, 0x1A]) + TEST_ADD_PERMISSIONALESS_DELEGATOR_TX_RAW
    (tx, leftover) = PVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert PVM_CODEC.pack_prefix(tx) == data

    packed_data = pack_codec(PVM_CODEC, tx)
    assert packed_data == DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + data

    (tx, leftover) = unpack_codec(AddPermissionlessDelegatorTx, PVM_CODEC, packed_data)
    assert len(leftover) == 0
    assert isinstance(tx, AddPermissionlessDelegatorTx)


def _owners(addresses: List[Address]) -> Secp256k1OutputOwners:
    return Secp256k1OutputOwners(
        locktime=Long(value=0),
        threshold=Int(value=1),
        addresses=ListStruct[Address](list=addresses),
    )


def test_get_signers_with_locked_utxo():
    addr_a = Address(value=bytes([0xAA] * 20))
    addr_b = Address(value=bytes([0xBB] * 20))
    asset_id = Id(value=bytes(range(32)))
    locktime = Long(value=2_000_000_000)

    locked_utxo = Utxo(
        utxo_id=UtxoId(id=Id(value=bytes([1] * 32)), output_idx=Int(value=0)),
        asset_id=asset_id,
        output=StakeableLockOut(
            locktime=locktime,
            transferable_output=Secp256k1TransferOutput(
                amount=Long(value=5_000), output_owners=_owners([addr_b, addr_a])
            ),
        ),
    )
    unlocked_utxo = Utxo(
        utxo_id=UtxoId(id=Id(value=bytes([2] * 32)), output_idx=Int(value=1)),
        asset_id=asset_id,
        output=Secp256k1TransferOutput(amount=Long(value=1_000), output_owners=_owners([addr_a])),
    )

    locked_input = TransferableInput(
        utxo_id=locked_utxo.utxo_id,
        asset_id=asset_id,
        input=StakeableLockIn(
            locktime=locktime,
            transferable_input=Secp256k1TransferInput(
                amount=Long(value=5_000), address_indices=ListStruct[Int](list=[Int(value=1)])
            ),
        ),
    )
    unlocked_input = TransferableInput(
        utxo_id=unlocked_utxo.utxo_id,
        asset_id=asset_id,
        input=Secp256k1TransferInput(amount=Long(value=1_000), address_indices=ListStruct[Int](list=[Int(value=0)])),
    )

    tx = AddPermissionlessDelegatorTx(
        base_tx=BaseTx(
            network_id=Int(value=1),
            blockchain_id=Id(value=bytes(32)),
            outputs=ListStruct[TransferableOutput](list=[]),
            inputs=ListStruct[TransferableInput](list=[locked_input, unlocked_input]),
            memo=ListStruct[Byte](list=[]),
        ),
        subnet_validator=SubnetValidator(
            validator=Validator(
                node_id=NodeId(value=bytes(20)),
                start_time=Long(value=0),
                end_time=Long(value=1),
                weight=Long(value=5_000),
            ),
            subnet_id=PRIMARY_NETWORK_ID,
        ),
        stake_outputs=ListStruct[TransferableOutput](list=[]),
        delegator_rewards_owner=_owners([addr_a]),
    )

    # utxo order differs from input order on purpose: lookup must go by input id
    signers = tx.get_signers([unlocked_utxo, locked_utxo])
    assert signers == [[addr_a], [addr_a]]
