"""Frozen proposed execution settings;this function never grants authorization."""


def solver_config():
    return dict(protocol_version="b0-direct-synthetic-acceptance-v0.1",default_execution_authorized=False,
        required_solver_version=[13,0,1],real_sdk_version_tested_in_this_stage=False,
        gurobi_parameters=dict(Threads=1,Seed=0,TimeLimit=30,SoftMemLimit=1,MemLimit=2,
                              MIPGap=0,MIPGapAbs=0,FeasibilityTol=1e-9,IntFeasTol=1e-9,OptimalityTol=1e-9),
        integer_replay_tolerance="1/1000000000",scaled_objective_tolerance=1e-7,
        cost_equality="EXACT_LCM_SCALED_INTEGER_NOT_FLOAT_TOLERANCE",
        objective_layers=["max_service","fix_service_min_same_cost"],
        R0_coordinate_optimization_calls=6,R1_coordinate_optimization_calls=6,
        joint_policy_box_limit=1000,joint_set_required_for_frozen_synthetic_tasks=True,
        stop_on_any_mismatch=True,on_timeout="UNCERTIFIED_STOP_NO_PARAMETER_CHANGE",
        memory_limit_scope="GUROBI_ENVIRONMENT_NOT_TOTAL_PYTHON_PROCESS",
        real_environment_license_check="DEFERRED_UNTIL_EXPLICIT_AUTHORIZATION")
