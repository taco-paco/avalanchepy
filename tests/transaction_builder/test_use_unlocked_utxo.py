# Based on https://github.com/ava-labs/avalanchejs/blob/06c8738c726ea774b26b54ce8dbdc6588fe137f6/src/vms/pvm/utxoCalculationFns/useUnlockedUTXOs.test.ts # noqa: E501

from avalanchepy.transaction_builder.types import (
    SpendOptions,
    UtxoCalculationParams,
    UtxoCalculationResult,
    UtxoCalculationState,
)
from avalanchepy.transaction_builder.use_unlocked_utxo import use_unlocked_utxo
from avalanchepy.types.avax.inputs.secp256k1_transfer_input import (
    Secp256k1TransferInput,
)
from avalanchepy.types.avax.outputs.secp256k1_transfer_output import (
    Secp256k1TransferOutput,
)
from avalanchepy.types.primitives.list_struct import ListStruct
from avalanchepy.types.primitives.long import Long
from tests.transaction_builder.conftest import (
    TEST_AVAX_ASSET_ID,
    TEST_OWNER_X_ADDRESS,
    TEST_UTXO_ID_1,
    get_stakeable_locked_utxo,
    get_utxo,
)

MIN_ISSUANCE_TIME = 1_000


def spend_options_at(min_issuance_time: int) -> SpendOptions:
    return SpendOptions(
        min_issuance_time=min_issuance_time,
        change_addresses=[TEST_OWNER_X_ADDRESS],
        threshold=1,
        memo=ListStruct(list=[]),
        locktime=0,
    )


def test_gas_stake_change():
    params = UtxoCalculationParams(
        utxos=[get_utxo(Long(value=10000))],
        from_addresses=[TEST_OWNER_X_ADDRESS],
        options=SpendOptions.default([TEST_OWNER_X_ADDRESS]),
    )
    state = UtxoCalculationState(
        amounts_to_burn={
            TEST_AVAX_ASSET_ID: 4900,
        },
        amounts_to_stake={
            TEST_AVAX_ASSET_ID: 4900,
        },
    )
    result = UtxoCalculationResult([], [], [])

    state, result = use_unlocked_utxo(params, state, result)
    assert len(result.change_outputs) == 1
    assert result.change_outputs[0].amount().value == 200

    assert len(result.stake_outputs) == 1
    assert result.stake_outputs[0].amount().value == 4900

    assert state.amounts_to_burn[TEST_AVAX_ASSET_ID] == 0


def _spend_locked_utxo(locktime: int):
    params = UtxoCalculationParams(
        utxos=[get_stakeable_locked_utxo(TEST_UTXO_ID_1, Long(value=10000), locktime=Long(value=locktime))],
        from_addresses=[TEST_OWNER_X_ADDRESS],
        options=spend_options_at(MIN_ISSUANCE_TIME),
    )
    state = UtxoCalculationState(
        amounts_to_burn={TEST_AVAX_ASSET_ID: 4900},
        amounts_to_stake={TEST_AVAX_ASSET_ID: 4900},
    )
    return use_unlocked_utxo(params, state, UtxoCalculationResult([], [], []))


def test_expired_locked_utxo_is_spent_as_unlocked():
    # A StakeableLockOut whose locktime has passed behaves like a plain TransferOutput: it is spent with a
    # plain TransferInput (not StakeableLockIn) and its value can pay fees and produce unlocked outputs.
    for locktime in (MIN_ISSUANCE_TIME - 1, MIN_ISSUANCE_TIME):
        state, result = _spend_locked_utxo(locktime)

        assert len(result.inputs) == 1
        assert isinstance(result.inputs[0].input, Secp256k1TransferInput)
        assert result.inputs[0].amount().value == 10000

        assert len(result.stake_outputs) == 1
        assert isinstance(result.stake_outputs[0].output, Secp256k1TransferOutput)
        assert result.stake_outputs[0].amount().value == 4900

        assert len(result.change_outputs) == 1
        assert result.change_outputs[0].amount().value == 200

        assert state.amounts_to_burn[TEST_AVAX_ASSET_ID] == 0
        assert state.amounts_to_stake[TEST_AVAX_ASSET_ID] == 0


def test_still_locked_utxo_is_skipped():
    # Still-locked UTXOs belong to use_spendable_locked_utxo; this step must leave them alone.
    state, result = _spend_locked_utxo(MIN_ISSUANCE_TIME + 1)

    assert result.inputs == []
    assert result.stake_outputs == []
    assert result.change_outputs == []
    assert state.amounts_to_burn[TEST_AVAX_ASSET_ID] == 4900
    assert state.amounts_to_stake[TEST_AVAX_ASSET_ID] == 4900
