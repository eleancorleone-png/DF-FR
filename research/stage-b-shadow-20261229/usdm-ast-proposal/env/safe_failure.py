"""Safe stage and exception enum only; no exception message or traceback."""
STAGES=frozenset({'AUTHORIZATION','RESERVATION','DEPENDENCY_IMPORT','SOURCE_SERVICE_EPOCH','SOURCE_STATE','WITNESSED_WINDOW','NUMERIC_PREDICATES','COMMIT_PROPOSAL','COMMIT_WITNESS','OBSERVATION_AUTHORIZATION','OBSERVATION_RESERVATION','OBSERVATION_WAIT','OBSERVATION_MATCH','COMMIT_OBSERVATION','COMMIT_OBSERVATION_WITNESS'})
CLASSES=frozenset({'ModuleNotFoundError','ImportError','ValueError','TypeError','AssertionError','FileNotFoundError','FileExistsError','PermissionError','OSError','TimeoutError','TimeoutExpired','CalledProcessError','OperationalError','DatabaseError','IntegrityError','DecimalException','InvalidOperation','Overflow','Underflow','Subnormal','Clamped','DivisionByZero','FloatOperation','KeyError','JSONDecodeError'})
def safe_failure(stage,error):
 s=stage if type(stage)is str and stage in STAGES else 'UNKNOWN_STAGE'
 c=type(error).__name__
 return {'status':'HOLD_LOCAL_NO_RETRY','stage':s,'exception_class':c if c in CLASSES else 'OTHER','market_values_output':0,'predicates_output':0,'source_times_output':0,'private_hashes_output':0,'network_requests':0,'economic_scoring':0,'real_orders':0}
