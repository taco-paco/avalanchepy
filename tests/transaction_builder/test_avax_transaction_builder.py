from avalanchepy.contants import PRIMARY_NETWORK_ID
from avalanchepy.transaction_builder import TransactionBuilder
from avalanchepy.transaction_builder.types import SpendOptions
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
from avalanchepy.types.avax.validator import Validator
from avalanchepy.types.codecs import PVM_CODEC
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.list_struct import ListStruct
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.primitives.node_id import NodeId
from avalanchepy.types.seder import Int
from tests.transaction_builder.conftest import (
    TEST_CONTEXT,
    TEST_OWNER_X_ADDRESS,
    TEST_UTXO_ID_1,
    TEST_UTXO_ID_2,
    get_stakeable_locked_utxo,
    get_transferable_input,
    get_transferable_output,
    get_utxo,
)

TEST_NODE_ID_STR = "NodeID-2m38qc95mhHXtrhjyGbe7r2NhniqHHJRB"


def test_build_add_permissionless_delegator_tx():
    transaction_builder = TransactionBuilder(TEST_CONTEXT)

    amount = Long(value=1800000)
    utxo_amount = Long(value=2 * (10**9))
    spend_options = SpendOptions.default([TEST_OWNER_X_ADDRESS])
    subnet_validator = SubnetValidator(
        validator=Validator(
            node_id=NodeId.from_string(TEST_NODE_ID_STR),
            start_time=Long(value=0),
            end_time=Long(value=120),
            weight=amount,
        ),
        subnet_id=PRIMARY_NETWORK_ID,
    )
    rewards_owner = Secp256k1OutputOwners(
        locktime=Long(value=0), threshold=Int(value=1), addresses=ListStruct[Address].empty()
    )
    actual_tx = transaction_builder.build_add_permissionless_delegator_tx(
        delegator=TEST_OWNER_X_ADDRESS,
        utxos=[get_utxo(utxo_amount)],
        subnet_validator=subnet_validator,
        rewards_owner=rewards_owner,
        options=spend_options,
    )

    add_primary_network_delegator_fee = Long(value=10000)
    expected = AddPermissionlessDelegatorTx(
        base_tx=BaseTx(
            network_id=TEST_CONTEXT.network_id,
            blockchain_id=TEST_CONTEXT.p_blockchain_id,
            outputs=ListStruct[TransferableOutput](
                list=[
                    get_transferable_output(
                        utxo_amount - amount - add_primary_network_delegator_fee,
                    )
                ]
            ),
            inputs=ListStruct[TransferableInput](list=[get_transferable_input(utxo_amount)]),
            memo=spend_options.memo,
        ),
        subnet_validator=subnet_validator,
        stake_outputs=ListStruct[TransferableOutput](list=[get_transferable_output(amount)]),
        delegator_rewards_owner=rewards_owner,
    )

    assert actual_tx == expected


def test_build_add_permissionless_delegator_tx_with_locked_utxo():
    # Stake comes from a still-locked UTXO; the fee is paid from an unlocked one (locked funds can't be burned).
    transaction_builder = TransactionBuilder(TEST_CONTEXT)

    min_issuance_time = 1_000
    locktime = Long(value=2_000)
    stake_amount = Long(value=1_800_000)
    locked_amount = Long(value=2_000_000)
    unlocked_amount = Long(value=1_000_000)
    fee = Long(value=10_000)

    locked_utxo = get_stakeable_locked_utxo(TEST_UTXO_ID_2, locked_amount, locktime=locktime)
    unlocked_utxo = get_utxo(unlocked_amount)  # TEST_UTXO_ID_1
    utxos = [locked_utxo, unlocked_utxo]

    spend_options = SpendOptions.default([TEST_OWNER_X_ADDRESS])
    spend_options.min_issuance_time = min_issuance_time
    subnet_validator = SubnetValidator(
        validator=Validator(
            node_id=NodeId.from_string(TEST_NODE_ID_STR),
            start_time=Long(value=0),
            end_time=Long(value=120),
            weight=stake_amount,
        ),
        subnet_id=PRIMARY_NETWORK_ID,
    )
    rewards_owner = Secp256k1OutputOwners(
        locktime=Long(value=0), threshold=Int(value=1), addresses=ListStruct[Address](list=[TEST_OWNER_X_ADDRESS])
    )

    tx = transaction_builder.build_add_permissionless_delegator_tx(
        delegator=TEST_OWNER_X_ADDRESS,
        utxos=utxos,
        subnet_validator=subnet_validator,
        rewards_owner=rewards_owner,
        options=spend_options,
    )

    # inputs are sorted by UTXO ID: TEST_UTXO_ID_1 (unlocked) < TEST_UTXO_ID_2 (locked)
    inputs = tx.base_tx.inputs.list
    assert [i.utxo_id.id for i in inputs] == [TEST_UTXO_ID_1, TEST_UTXO_ID_2]
    assert isinstance(inputs[0].input, Secp256k1TransferInput)
    assert inputs[0].input.amount == unlocked_amount
    assert isinstance(inputs[1].input, StakeableLockIn)
    assert inputs[1].input.locktime == locktime
    assert inputs[1].input.amount == locked_amount

    # the whole stake is locked, keeping the UTXO's locktime
    stake = tx.stake_outputs.list
    assert len(stake) == 1
    assert isinstance(stake[0].output, StakeableLockOut)
    assert stake[0].output.locktime == locktime
    assert stake[0].amount() == stake_amount

    # change: unlocked remainder after the fee, plus the locked excess (still locked).
    # Sorted by serialized bytes: TransferOutput (type 7) before StakeableLockOut (type 22).
    change = tx.base_tx.outputs.list
    assert len(change) == 2
    assert isinstance(change[0].output, Secp256k1TransferOutput)
    assert change[0].amount() == unlocked_amount - fee
    assert isinstance(change[1].output, StakeableLockOut)
    assert change[1].output.locktime == locktime
    assert change[1].amount() == locked_amount - stake_amount

    # value is conserved: inputs == outputs + stake + fee
    total_in = sum(i.amount().value for i in inputs)
    total_out = sum(o.amount().value for o in change) + sum(o.amount().value for o in stake)
    assert total_in == total_out + fee.value

    # the built tx round-trips through the codec and its signers resolve
    data = PVM_CODEC.pack_prefix(tx)
    decoded, leftover = PVM_CODEC.unpack_prefix(data)
    assert leftover == b""
    assert PVM_CODEC.pack_prefix(decoded) == data
    assert tx.get_signers(utxos) == [[TEST_OWNER_X_ADDRESS], [TEST_OWNER_X_ADDRESS]]
