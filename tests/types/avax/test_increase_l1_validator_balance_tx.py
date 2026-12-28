from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.increase_l1_validator_balance_tx import (
    IncreaseL1ValidatorBalanceTx,
)
from avalanchepy.types.avax.inputs.transferable_input import TransferableInput
from avalanchepy.types.avax.outputs.transferable_output import TransferableOutput
from avalanchepy.types.codecs import DEFAULT_CODEC_VERSION, PVM_CODEC
from avalanchepy.types.primitives.id import Id
from avalanchepy.types.primitives.list_struct import ListStruct
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.utils import pack_codec, unpack_codec
from tests.transaction_builder.conftest import (
    TEST_CONTEXT,
    TEST_OWNER_X_ADDRESS,
    get_transferable_input,
    get_transferable_output,
    get_utxo,
)

# avalanchejs src/fixtures/pvm.ts: increaseL1ValidatorBalanceTxBytes() = baseTxbytes() ‖ idBytes() ‖ bigIntPrBytes()
INCREASE_L1_VALIDATOR_BALANCE_TX_RAW = bytes.fromhex(
    "0000000ddbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000002dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e84800000000d"
    "000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fcdbcf890f"
    "77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e8480"
    "0000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fc"
    "00000002dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001000000020102dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000000001e"
    "8480"
)
INCREASE_L1_VALIDATOR_BALANCE_TX_TYPE_ID = bytes([0, 0, 0, 0x26])  # 38

FIXTURE_ID = Id(value=bytes.fromhex("dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db"))


def test_increase_l1_validator_balance_tx_roundtrip():
    raw = INCREASE_L1_VALIDATOR_BALANCE_TX_RAW
    (tx, leftover) = IncreaseL1ValidatorBalanceTx.deserialize(raw, PVM_CODEC)
    assert len(leftover) == 0
    assert tx.serialize(PVM_CODEC) == raw

    assert tx.base_tx.network_id.value == 13
    assert tx.validation_id == FIXTURE_ID
    assert tx.balance.value == 2_000_000

    data = INCREASE_L1_VALIDATOR_BALANCE_TX_TYPE_ID + raw
    (tx, leftover) = PVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert isinstance(tx, IncreaseL1ValidatorBalanceTx)
    assert PVM_CODEC.pack_prefix(tx) == data

    packed_data = pack_codec(PVM_CODEC, tx)
    assert packed_data == DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + data

    (tx, leftover) = unpack_codec(IncreaseL1ValidatorBalanceTx, PVM_CODEC, packed_data)
    assert len(leftover) == 0
    assert isinstance(tx, IncreaseL1ValidatorBalanceTx)


def test_increase_l1_validator_balance_tx_get_signers():
    utxo_amount = Long(value=2_000_000)
    balance = Long(value=1_000_000)
    fee = Long(value=10_000)

    tx = IncreaseL1ValidatorBalanceTx(
        base_tx=BaseTx(
            network_id=TEST_CONTEXT.network_id,
            blockchain_id=TEST_CONTEXT.p_blockchain_id,
            outputs=ListStruct[TransferableOutput](list=[get_transferable_output(utxo_amount - balance - fee)]),
            inputs=ListStruct[TransferableInput](list=[get_transferable_input(utxo_amount)]),
            memo=ListStruct(list=[]),
        ),
        validation_id=FIXTURE_ID,
        balance=balance,
    )

    # one signer list per base input; no auth credential
    assert tx.get_signers([get_utxo(utxo_amount)]) == [[TEST_OWNER_X_ADDRESS]]
