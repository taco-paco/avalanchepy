import pytest

from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.import_tx import ImportTx
from avalanchepy.types.avax.inputs.secp256k1_transfer_input import (
    Secp256k1TransferInput,
)
from avalanchepy.types.avax.inputs.transferable_input import TransferableInput
from avalanchepy.types.avax.outputs.secp256k1_output_owners import Secp256k1OutputOwners
from avalanchepy.types.avax.outputs.secp256k1_transfer_output import (
    Secp256k1TransferOutput,
)
from avalanchepy.types.avax.outputs.transferable_output import TransferableOutput
from avalanchepy.types.avax.utxo import Utxo
from avalanchepy.types.avax.utxoid import UtxoId
from avalanchepy.types.codecs import DEFAULT_CODEC_VERSION, PVM_CODEC
from avalanchepy.types.primitives.address import Address
from avalanchepy.types.primitives.id import Id
from avalanchepy.types.primitives.list_struct import ListStruct
from avalanchepy.types.primitives.long import Long
from avalanchepy.types.seder import Int
from avalanchepy.types.utils import pack_codec, unpack_codec
from tests.transaction_builder.conftest import (
    TEST_AVAX_ASSET_ID,
    TEST_CONTEXT,
    TEST_OWNER_X_ADDRESS,
    TEST_UTXO_ID_2,
    get_transferable_input,
    get_transferable_output,
    get_utxo,
)

# avalanchejs src/fixtures/pvm.ts: importTxBytes() = baseTxbytes() ‖ idBytes() ‖ 2 × transferableInputBytes()
IMPORT_TX_RAW = bytes.fromhex(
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
    "890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96857648b72b77"
    "f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e848000000003000000030000000200000001dbcf"
    "890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db00000005dbcf890f77f49b96857648b72b77"
    "f9f82937f28a68704af05da0dc12ba53f2db0000000500000000001e848000000003000000030000000200000001"
)
IMPORT_TX_TYPE_ID = bytes([0, 0, 0, 0x11])  # 17

FIXTURE_ID = Id(value=bytes.fromhex("dbcf890f77f49b96857648b72b77f9f82937f28a68704af05da0dc12ba53f2db"))

IMPORTED_OWNER = Address(value=bytes([7] * 20))


def test_import_tx_roundtrip():
    (tx, leftover) = ImportTx.deserialize(IMPORT_TX_RAW, PVM_CODEC)
    assert len(leftover) == 0
    assert tx.serialize(PVM_CODEC) == IMPORT_TX_RAW

    assert tx.base_tx.network_id.value == 13
    assert tx.source_chain == FIXTURE_ID
    assert len(tx.imported_inputs) == 2
    assert all(tx_input.amount().value == 2_000_000 for tx_input in tx.imported_inputs)

    data = IMPORT_TX_TYPE_ID + IMPORT_TX_RAW
    (tx, leftover) = PVM_CODEC.unpack_prefix(data)
    assert len(leftover) == 0
    assert isinstance(tx, ImportTx)
    assert PVM_CODEC.pack_prefix(tx) == data

    packed_data = pack_codec(PVM_CODEC, tx)
    assert packed_data == DEFAULT_CODEC_VERSION.serialize(PVM_CODEC) + data

    (tx, leftover) = unpack_codec(ImportTx, PVM_CODEC, packed_data)
    assert len(leftover) == 0
    assert isinstance(tx, ImportTx)


def _imported_utxo(amount: Long) -> Utxo:
    # A source-chain shared-memory UTXO, owned by a different address than the P-Chain UTXO.
    return Utxo(
        utxo_id=UtxoId(id=TEST_UTXO_ID_2, output_idx=Int(value=0)),
        asset_id=TEST_AVAX_ASSET_ID,
        output=Secp256k1TransferOutput(
            amount=amount,
            output_owners=Secp256k1OutputOwners(
                locktime=Long(value=0),
                threshold=Int(value=1),
                addresses=ListStruct[Address](list=[IMPORTED_OWNER]),
            ),
        ),
    )


def _import_tx(base_amount: Long, imported_amount: Long) -> ImportTx:
    fee = Long(value=10_000)
    return ImportTx(
        base_tx=BaseTx(
            network_id=TEST_CONTEXT.network_id,
            blockchain_id=TEST_CONTEXT.p_blockchain_id,
            outputs=ListStruct[TransferableOutput](list=[get_transferable_output(base_amount + imported_amount - fee)]),
            inputs=ListStruct[TransferableInput](list=[get_transferable_input(base_amount)]),
            memo=ListStruct(list=[]),
        ),
        source_chain=FIXTURE_ID,
        imported_inputs=ListStruct[TransferableInput](
            list=[
                TransferableInput(
                    utxo_id=UtxoId(id=TEST_UTXO_ID_2, output_idx=Int(value=0)),
                    asset_id=TEST_AVAX_ASSET_ID,
                    input=Secp256k1TransferInput(
                        amount=imported_amount,
                        address_indices=ListStruct[Int](list=[Int(value=0)]),
                    ),
                )
            ]
        ),
    )


def test_import_tx_get_signers():
    base_amount = Long(value=1_000_000)
    imported_amount = Long(value=2_000_000)
    tx = _import_tx(base_amount, imported_amount)

    # base inputs first, then imported inputs; UTXO order in the argument doesn't matter
    utxos = [_imported_utxo(imported_amount), get_utxo(base_amount)]
    assert tx.get_signers(utxos) == [[TEST_OWNER_X_ADDRESS], [IMPORTED_OWNER]]


def test_import_tx_get_signers_requires_imported_utxos():
    base_amount = Long(value=1_000_000)
    tx = _import_tx(base_amount, Long(value=2_000_000))

    # without the source chain's UTXOs, the imported input's signers can't be resolved
    with pytest.raises(KeyError):
        tx.get_signers([get_utxo(base_amount)])
