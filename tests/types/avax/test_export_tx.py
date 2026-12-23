from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.export_tx import ExportTx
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

# avalanchejs src/fixtures/pvm.ts: exportTxBytes() = baseTxbytes() ‖ idBytes() ‖ 2 × transferableOutputBytes()
EXPORT_TX_RAW = bytes.fromhex(
    "0000000ddbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000002dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e84800000000d"
    "000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fcdbcf890f"
    "77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e8480"
    "0000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fc"
    "00000002dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001000000020102dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000002dbcf"
    "890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e"
    "84800000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf"
    "52fcdbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e84800000"
    "0000001e84800000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc"
    "4c2a57bf52fc"
)
EXPORT_TX_TYPE_ID = bytes([0, 0, 0, 0x12])  # 18

FIXTURE_ID = Id(value=bytes.fromhex("dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db"))


def test_export_tx_roundtrip():
    (tx, leftover) = ExportTx.deserialize(EXPORT_TX_RAW, PVM_CODEC)
    assert len(leftover) == 0
    assert tx.serialize(PVM_CODEC) == EXPORT_TX_RAW

    assert tx.base_tx.network_id.value == 13
    assert tx.destination_chain == FIXTURE_ID
    assert len(tx.exported_outputs) == 2
    assert all(output.amount().value == 2_000_000 for output in tx.exported_outputs)

    data = EXPORT_TX_TYPE_ID + EXPORT_TX_RAW
    (tx, leftover) = PVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert isinstance(tx, ExportTx)
    assert PVM_CODEC.pack_prefix(tx) == data

    packed_data = pack_codec(PVM_CODEC, tx)
    assert packed_data == DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + data

    (tx, leftover) = unpack_codec(ExportTx, PVM_CODEC, packed_data)
    assert len(leftover) == 0
    assert isinstance(tx, ExportTx)


def test_export_tx_get_signers():
    utxo_amount = Long(value=2_000_000)
    exported_amount = Long(value=1_000_000)
    fee = Long(value=10_000)

    tx = ExportTx(
        base_tx=BaseTx(
            network_id=TEST_CONTEXT.network_id,
            blockchain_id=TEST_CONTEXT.p_blockchain_id,
            outputs=ListStruct[TransferableOutput](list=[get_transferable_output(utxo_amount - exported_amount - fee)]),
            inputs=ListStruct[TransferableInput](list=[get_transferable_input(utxo_amount)]),
            memo=ListStruct(list=[]),
        ),
        destination_chain=FIXTURE_ID,
        exported_outputs=ListStruct[TransferableOutput](list=[get_transferable_output(exported_amount)]),
    )

    # one signer list per base input; exported outputs add none
    assert tx.get_signers([get_utxo(utxo_amount)]) == [[TEST_OWNER_X_ADDRESS]]
