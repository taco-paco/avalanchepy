import hashlib

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.credential import Credential
from avalanchepy.types.avax.inputs.secp256k1_signature import Secp256k1Signature
from avalanchepy.types.avax.inputs.transferable_input import TransferableInput
from avalanchepy.types.avax.outputs.transferable_output import TransferableOutput
from avalanchepy.types.avax.signed_tx import SignedTx
from avalanchepy.types.codecs import AVM_CODEC, DEFAULT_CODEC_VERSION, PVM_CODEC
from avalanchepy.types.primitives.list_struct import ListStruct
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.utils import pack_codec, pack_codec_direct, unpack_codec, unpack_codec_direct
from tests.transaction_builder.conftest import (
    TEST_CONTEXT,
    TEST_OWNER_X_ADDRESS,
    get_transferable_input,
    get_transferable_output,
    get_utxo,
)

# avalanchejs src/fixtures/avax.ts: baseTxbytes(). Network 13, 2 outputs, 2 inputs, memo 0x0102.
BASE_TX_RAW = bytes.fromhex(
    "0000000ddbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000002dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e84800000000d"
    "000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fcdbcf890f"
    "77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e8480"
    "0000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fc"
    "00000002dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001000000020102"
)
PVM_BASE_TX_TYPE_ID = bytes([0, 0, 0, 0x22])  # 34


def test_base_tx():
    data = bytes([
        # type_id:
        0x00, 0x00, 0x00, 0x00,
        # networkID:
        0x00, 0x00, 0x30, 0x39,
        # blockchainID:
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        # number of outputs:
        0x00, 0x00, 0x00, 0x01,
        # transferable output:
        0x68, 0x70, 0xb7, 0xd6, 0x6a, 0xc3, 0x25, 0x40,
        0x31, 0x13, 0x79, 0xe5, 0xb5, 0xdb, 0xad, 0x28,
        0xec, 0x7e, 0xb8, 0xdd, 0xbf, 0xc8, 0xf4, 0xd6,
        0x72, 0x99, 0xeb, 0xb4, 0x84, 0x75, 0x90, 0x7a,
        0x00, 0x00, 0x00, 0x07, 0x00, 0x00, 0x00, 0x00,
        0xee, 0x5b, 0xe5, 0xc0, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01,
        0x00, 0x00, 0x00, 0x01, 0xda, 0x2b, 0xee, 0x01,
        0xbe, 0x82, 0xec, 0xc0, 0x0c, 0x34, 0xf3, 0x61,
        0xed, 0xa8, 0xeb, 0x30, 0xfb, 0x5a, 0x71, 0x5c,
        # number of inputs:
        0x00, 0x00, 0x00, 0x01,
        # transferable input:
        0xdf, 0xaf, 0xbd, 0xf5, 0xc8, 0x1f, 0x63, 0x5c,
        0x92, 0x57, 0x82, 0x4f, 0xf2, 0x1c, 0x8e, 0x3e,
        0x6f, 0x7b, 0x63, 0x2a, 0xc3, 0x06, 0xe1, 0x14,
        0x46, 0xee, 0x54, 0x0d, 0x34, 0x71, 0x1a, 0x15,
        0x00, 0x00, 0x00, 0x01,
        0x68, 0x70, 0xb7, 0xd6, 0x6a, 0xc3, 0x25, 0x40,
        0x31, 0x13, 0x79, 0xe5, 0xb5, 0xdb, 0xad, 0x28,
        0xec, 0x7e, 0xb8, 0xdd, 0xbf, 0xc8, 0xf4, 0xd6,
        0x72, 0x99, 0xeb, 0xb4, 0x84, 0x75, 0x90, 0x7a,
        0x00, 0x00, 0x00, 0x05, 0x00, 0x00, 0x00, 0x00,
        0xee, 0x6b, 0x28, 0x00, 0x00, 0x00, 0x00, 0x01,
        0x00, 0x00, 0x00, 0x00,
        # Memo length:
        0x00, 0x00, 0x00, 0x00,
    ])  # fmt: skip

    (tx, leftover) = AVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert AVM_CODEC.pack_prefix(tx) == data


def test_pvm_base_tx_roundtrip():
    (tx, leftover) = BaseTx.deserialize(BASE_TX_RAW, PVM_CODEC)
    assert len(leftover) == 0
    assert tx.serialize(PVM_CODEC) == BASE_TX_RAW
    assert tx.network_id.value == 13
    assert len(tx.outputs) == 2
    assert len(tx.inputs) == 2
    assert [b.value for b in tx.memo] == [0x01, 0x02]

    # standalone P-Chain tx: type ID 34
    data = PVM_BASE_TX_TYPE_ID + BASE_TX_RAW
    (tx, leftover) = PVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert isinstance(tx, BaseTx)
    assert PVM_CODEC.pack_prefix(tx) == data

    # unsigned bytes (what gets hashed and signed)
    packed_data = pack_codec(PVM_CODEC, tx)
    assert packed_data == DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + data
    (tx, leftover) = unpack_codec(BaseTx, PVM_CODEC, packed_data)
    assert len(leftover) == 0
    assert isinstance(tx, BaseTx)


def test_pvm_base_tx_signed_roundtrip():
    (unsigned_tx, _) = BaseTx.deserialize(BASE_TX_RAW, PVM_CODEC)

    # one credential per input, one 65-byte signature each
    credentials = ListStruct[Credential](
        list=[
            Credential(signatures=ListStruct[Secp256k1Signature](list=[Secp256k1Signature(value=bytes([i]) * 65)]))
            for i in range(len(unsigned_tx.inputs))
        ]
    )
    signed_bytes = pack_codec_direct(PVM_CODEC, SignedTx(unsigned_transaction=unsigned_tx, credentials=credentials))

    # codec version ‖ type ID 34 ‖ body ‖ credentials
    assert signed_bytes.startswith(DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + PVM_BASE_TX_TYPE_ID + BASE_TX_RAW)

    (signed_tx, leftover) = unpack_codec_direct(SignedTx, PVM_CODEC, signed_bytes)
    assert len(leftover) == 0
    assert isinstance(signed_tx.unsigned_transaction, BaseTx)
    assert len(signed_tx.credentials) == 2
    assert pack_codec_direct(PVM_CODEC, signed_tx) == signed_bytes
    assert signed_tx.id().value == hashlib.sha256(signed_bytes).digest()


def test_pvm_base_tx_get_signers():
    utxo_amount = Long(value=2_000_000)
    fee = Long(value=10_000)

    tx = BaseTx(
        network_id=TEST_CONTEXT.network_id,
        blockchain_id=TEST_CONTEXT.p_blockchain_id,
        outputs=ListStruct[TransferableOutput](list=[get_transferable_output(utxo_amount - fee)]),
        inputs=ListStruct[TransferableInput](list=[get_transferable_input(utxo_amount)]),
        memo=ListStruct(list=[]),
    )

    assert tx.get_signers([get_utxo(utxo_amount)]) == [[TEST_OWNER_X_ADDRESS]]
