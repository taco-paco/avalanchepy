import pytest

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.create_subnet_tx import CreateSubnetTx
from avalanchepy.types.avax.inputs.transferable_input import TransferableInput
from avalanchepy.types.avax.outputs.secp256k1_output_owners import Secp256k1OutputOwners
from avalanchepy.types.avax.outputs.secp256k1_transfer_output import (
    Secp256k1TransferOutput,
)
from avalanchepy.types.avax.outputs.transferable_output import TransferableOutput
from avalanchepy.types.codecs import DEFAULT_CODEC_VERSION, PVM_CODEC
from avalanchepy.types.errors import DeserializationError
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.list_struct import ListStruct
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.seder import Int
from avalanchepy.types.utils import pack_codec, unpack_codec
from tests.transaction_builder.conftest import (
    TEST_CONTEXT,
    TEST_OWNER_X_ADDRESS,
    get_transferable_input,
    get_transferable_output,
    get_utxo,
)

# avalanchejs src/fixtures/pvm.ts: createSubnetTxBytes() = baseTxbytes() ‖ bytesForInt(11) ‖ outputOwnerBytes()
CREATE_SUBNET_TX_RAW = bytes.fromhex(
    "0000000ddbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000002dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e84800000000d"
    "000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fcdbcf890f"
    "77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000700000000001e848000000000001e8480"
    "0000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fc"
    "00000002dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "00000001dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96"
    "857648b72b77f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e8480000000030000000300000002"
    "000000010000000201020000000b00000000001e84800000000d000000028db97c7cece249c2b98bdc0226cc4c2a57bf"
    "52fc8db97c7cece249c2b98bdc0226cc4c2a57bf52fc"
)
CREATE_SUBNET_TX_TYPE_ID = bytes([0, 0, 0, 0x10])  # 16

# prefixed owner = type ID (4) ‖ locktime (8) ‖ threshold (4) ‖ 2 addresses (4 + 2 × 20)
PREFIXED_OWNER_LEN = 4 + 8 + 4 + 4 + 2 * 20
FIXTURE_ADDRESS = Address(value=bytes.fromhex("8db97c7cece249c2b98bdc0226cc4c2a57bf52fc"))


def test_create_subnet_tx_roundtrip():
    (tx, leftover) = CreateSubnetTx.deserialize(CREATE_SUBNET_TX_RAW, PVM_CODEC)
    assert len(leftover) == 0
    assert tx.serialize(PVM_CODEC) == CREATE_SUBNET_TX_RAW

    assert tx.base_tx.network_id.value == 13
    assert tx.owner.locktime.value == 2_000_000
    assert tx.owner.threshold.value == 13
    assert list(tx.owner.addresses) == [FIXTURE_ADDRESS, FIXTURE_ADDRESS]

    data = CREATE_SUBNET_TX_TYPE_ID + CREATE_SUBNET_TX_RAW
    (tx, leftover) = PVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert isinstance(tx, CreateSubnetTx)
    assert PVM_CODEC.pack_prefix(tx) == data

    packed_data = pack_codec(PVM_CODEC, tx)
    assert packed_data == DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + data

    (tx, leftover) = unpack_codec(CreateSubnetTx, PVM_CODEC, packed_data)
    assert len(leftover) == 0
    assert isinstance(tx, CreateSubnetTx)


def test_create_subnet_tx_rejects_non_owner_type():
    # Same base tx, but the owner slot holds a TransferOutput (type 7) instead of OutputOwners (type 11).
    base_tx_bytes = CREATE_SUBNET_TX_RAW[:-PREFIXED_OWNER_LEN]
    not_an_owner = Secp256k1TransferOutput(
        amount=Long(value=1),
        output_owners=Secp256k1OutputOwners(
            locktime=Long(value=0), threshold=Int(value=1), addresses=ListStruct[Address](list=[FIXTURE_ADDRESS])
        ),
    )
    data = base_tx_bytes + PVM_CODEC.pack_prefix(not_an_owner)

    with pytest.raises(DeserializationError):
        CreateSubnetTx.deserialize(data, PVM_CODEC)


def test_create_subnet_tx_get_signers():
    utxo_amount = Long(value=2_000_000)
    fee = Long(value=10_000)

    tx = CreateSubnetTx(
        base_tx=BaseTx(
            network_id=TEST_CONTEXT.network_id,
            blockchain_id=TEST_CONTEXT.p_blockchain_id,
            outputs=ListStruct[TransferableOutput](list=[get_transferable_output(utxo_amount - fee)]),
            inputs=ListStruct[TransferableInput](list=[get_transferable_input(utxo_amount)]),
            memo=ListStruct(list=[]),
        ),
        owner=Secp256k1OutputOwners(
            locktime=Long(value=0), threshold=Int(value=1), addresses=ListStruct[Address](list=[FIXTURE_ADDRESS])
        ),
    )

    # one signer list per base input; the owner adds none
    assert tx.get_signers([get_utxo(utxo_amount)]) == [[TEST_OWNER_X_ADDRESS]]
