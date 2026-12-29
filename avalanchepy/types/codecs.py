from avalanchepy.types.avax.add_permissionless_delegator_tx import (
    AddPermissionlessDelegatorTx,
)
from avalanchepy.types.avax.base_tx import BaseTx
from avalanchepy.types.avax.create_subnet_tx import CreateSubnetTx
from avalanchepy.types.avax.credential import Credential
from avalanchepy.types.avax.export_tx import ExportTx
from avalanchepy.types.avax.import_tx import ImportTx
from avalanchepy.types.avax.increase_l1_validator_balance_tx import (
    IncreaseL1ValidatorBalanceTx,
)
from avalanchepy.types.avax.inputs.secp256k1_transfer_input import (
    Secp256k1TransferInput,
)
from avalanchepy.types.avax.inputs.stakeable_lock_in import StakeableLockIn
from avalanchepy.types.avax.outputs.secp256k1_output_owners import Secp256k1OutputOwners
from avalanchepy.types.avax.outputs.secp256k1_transfer_output import (
    Secp256k1TransferOutput,
)
from avalanchepy.types.avax.outputs.stakeable_lock_out import StakeableLockOut
from avalanchepy.types.avax.set_l1_validator_weight_tx import SetL1ValidatorWeightTx
from avalanchepy.types.primitives.short import Short
from avalanchepy.types.seder import Codec

# based on https://github.com/ava-labs/avalanchejs/blob/06c8738c726ea774b26b54ce8dbdc6588fe137f6/src/serializable/pvm/codec.ts#L30
# now contains only relevant types
PVM_CODEC = Codec(
    5 * [None]  # 0-4
    + [Secp256k1TransferInput]  # 5
    + [None]  # 6
    + [Secp256k1TransferOutput]  # 7
    + [None]  # 8
    + [Credential]  # 9
    + [None]  # 10
    + [Secp256k1OutputOwners]  # 11
    + 4 * [None]  # 12 - 15
    + [CreateSubnetTx]  # 16
    + [ImportTx]  # 17
    + [ExportTx]  # 18
    + 2 * [None]  # 19 - 20
    + [StakeableLockIn]  # 21
    + [StakeableLockOut]  # 22
    + 3 * [None]  # 23 - 25
    + [AddPermissionlessDelegatorTx]  # 26
    + 7 * [None]  # 27 - 33
    + [BaseTx]  # 34
    + 2 * [None]  # 35 - 36
    + [SetL1ValidatorWeightTx]  # 37
    + [IncreaseL1ValidatorBalanceTx]  # 38
)

# https://github.com/ava-labs/avalanchejs/blob/06c8738c726ea774b26b54ce8dbdc6588fe137f6/src/serializable/avm/codec.ts#L19
AVM_CODEC = Codec(
    [BaseTx]
    + 4 * [None]  # 1-4
    + [Secp256k1TransferInput]  # 5
    + [None]  # 6
    + [Secp256k1TransferOutput]  # 7
    + 3 * [None]  # 8-10
    + [Secp256k1OutputOwners]  # 11
)

DEFAULT_CODEC_VERSION = Short(value=0)
