from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.inputs.transferable_input import TransferableInput
from avalanchepy.types.avax.outputs.transferable_output import TransferableOutput
from avalanchepy.types.avax.set_l1_validator_weight_tx import SetL1ValidatorWeightTx
from avalanchepy.types.codecs import DEFAULT_CODEC_VERSION, PVM_CODEC
from avalanchepy.types.primitives.byte import Byte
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

# avalanchejs src/fixtures/pvm.ts: setL1ValidatorWeightTxBytes() = baseTxbytes() ‖ bytesBytes()
SET_L1_VALIDATOR_WEIGHT_TX_RAW = bytes.fromhex(
    "0000000ddbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000002dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e84800000000d"
    "000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fcdbcf890f"
    "77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e8480"
    "0000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fc"
    "00000002dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001000000020102000000020102"
)
SET_L1_VALIDATOR_WEIGHT_TX_TYPE_ID = bytes([0, 0, 0, 0x25])  # 37


def test_set_l1_validator_weight_tx_roundtrip():
    raw = SET_L1_VALIDATOR_WEIGHT_TX_RAW
    (tx, leftover) = SetL1ValidatorWeightTx.deserialize(raw, PVM_CODEC)
    assert len(leftover) == 0
    assert tx.serialize(PVM_CODEC) == raw

    assert tx.base_tx.network_id.value == 13
    assert [b.value for b in tx.message] == [0x01, 0x02]

    data = SET_L1_VALIDATOR_WEIGHT_TX_TYPE_ID + raw
    (tx, leftover) = PVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert isinstance(tx, SetL1ValidatorWeightTx)
    assert PVM_CODEC.pack_prefix(tx) == data

    packed_data = pack_codec(PVM_CODEC, tx)
    assert packed_data == DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + data

    (tx, leftover) = unpack_codec(SetL1ValidatorWeightTx, PVM_CODEC, packed_data)
    assert len(leftover) == 0
    assert isinstance(tx, SetL1ValidatorWeightTx)


def test_set_l1_validator_weight_tx_get_signers():
    utxo_amount = Long(value=2_000_000)
    fee = Long(value=10_000)

    tx = SetL1ValidatorWeightTx(
        base_tx=BaseTx(
            network_id=TEST_CONTEXT.network_id,
            blockchain_id=TEST_CONTEXT.p_blockchain_id,
            outputs=ListStruct[TransferableOutput](list=[get_transferable_output(utxo_amount - fee)]),
            inputs=ListStruct[TransferableInput](list=[get_transferable_input(utxo_amount)]),
            memo=ListStruct(list=[]),
        ),
        message=ListStruct[Byte](list=[Byte(value=0x01), Byte(value=0x02)]),
    )

    # one signer list per base input; the Warp message is the authorization, so no extra credential
    assert tx.get_signers([get_utxo(utxo_amount)]) == [[TEST_OWNER_X_ADDRESS]]
