"""
Secure sandbox for executing LLM-generated feature code.
Uses RestrictedPython for safe execution.

FIX: RestrictedPython is now REQUIRED, not optional.
"""
import pandas as pd
import numpy as np
from typing import Callable, Dict, Any, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class SandboxError(Exception):
    """Error during sandboxed code execution."""
    pass

class FeatureSandbox:
    """
    Secure sandbox for LLM-generated feature extraction code.
    
    Uses RestrictedPython to prevent:
    - File system access
    - Network access
    - Dangerous builtins (exec, eval, compile, etc.)
    - Import statements
    - Attribute access to private/dunder methods
    
    FIX: RestrictedPython is now required, not optional.
    """
    
    # Safe builtins for feature computation
    SAFE_BUILTINS = {
        'True': True,
        'False': False,
        'None': None,
        'abs': abs,
        'all': all,
        'any': any,
        'bool': bool,
        'dict': dict,
        'enumerate': enumerate,
        'filter': filter,
        'float': float,
        'int': int,
        'len': len,
        'list': list,
        'map': map,
        'max': max,
        'min': min,
        'range': range,
        'round': round,
        'set': set,
        'sorted': sorted,
        'str': str,
        'sum': sum,
        'tuple': tuple,
        'zip': zip,
        'isinstance': isinstance,
        'hasattr': hasattr,
    }
    
    # Disallowed patterns in code (checked before compilation)
    DISALLOWED_PATTERNS = [
        '__import__', 'import ', 'from ',
        'exec', 'eval', 'compile',
        'open(', 'file(',
        'os.', 'sys.', 'subprocess',
        'socket', 'urllib', 'requests',
        '__builtins__', '__globals__', '__locals__',
        '__code__', '__class__', '__bases__',
        'breakpoint', 'input(',
    ]
    
    def __init__(self):
        self._init_restricted_python()
    
    def _init_restricted_python(self):
        """Initialize RestrictedPython - REQUIRED."""
        try:
            from RestrictedPython import compile_restricted, safe_globals
            from RestrictedPython.Guards import safe_builtins, guarded_iter_unpack_sequence
            from RestrictedPython.Eval import default_guarded_getiter, default_guarded_getitem
            self._compile_restricted = compile_restricted
            self._safe_builtins = safe_builtins
            self._guarded_iter_unpack_sequence = guarded_iter_unpack_sequence
            self._default_guarded_getiter = default_guarded_getiter
            self._default_guarded_getitem = default_guarded_getitem
            logger.info("RestrictedPython initialized successfully")
        except ImportError:
            raise ImportError(
                "RestrictedPython is REQUIRED for security. "
                "Install it with: pip install RestrictedPython>=7.0"
            )
    
    def validate_code(self, code: str) -> List[str]:
        """Check code for disallowed patterns before compilation."""
        issues = []
        code_lower = code.lower()
        
        for pattern in self.DISALLOWED_PATTERNS:
            if pattern.lower() in code_lower:
                issues.append(f"Disallowed pattern: '{pattern}'")
        
        return issues
    
    def compile_feature(self, code: str, feature_name: str) -> Callable:
        """
        Safely compile feature code into a callable.
        
        Args:
            code: Python code defining extract_feature function
            feature_name: Name of the feature (for error messages)
            
        Returns:
            Callable that extracts the feature from a prefix DataFrame
            
        Raises:
            SandboxError: If code is invalid or unsafe
        """
        # Pre-validation
        issues = self.validate_code(code)
        if issues:
            raise SandboxError(f"Code validation failed for '{feature_name}': {issues}")
        
        try:
            byte_code = self._compile_restricted(code, filename=f'<{feature_name}>', mode='exec')
        except SyntaxError as e:
            raise SandboxError(f"Syntax error in '{feature_name}': {e}")
        
        # Handle different RestrictedPython versions
        # In 7.x+, compile_restricted returns a code object directly
        # In older versions, it returns a CompileResult with .code and .errors
        if hasattr(byte_code, 'errors') and byte_code.errors:
            raise SandboxError(f"Compilation errors in '{feature_name}': {byte_code.errors}")
        
        # Get the actual code object
        if hasattr(byte_code, 'code'):
            compiled_code = byte_code.code
        else:
            compiled_code = byte_code  # Already a code object in newer versions
        
        if compiled_code is None:
            raise SandboxError(f"Compilation failed for '{feature_name}'")
        
        # Create restricted namespace
        namespace = {
            '__builtins__': self._safe_builtins,
            '_getiter_': self._default_guarded_getiter,
            '_getitem_': self._default_guarded_getitem,
            '_iter_unpack_sequence_': self._guarded_iter_unpack_sequence,
            'pd': pd,
            'np': np,
            'datetime': datetime,
            'timedelta': timedelta,
        }
        
        try:
            exec(compiled_code, namespace)
        except Exception as e:
            raise SandboxError(f"Execution error in '{feature_name}': {e}")
        
        if 'extract_feature' not in namespace:
            raise SandboxError(f"No 'extract_feature' function defined in '{feature_name}'")
        
        return namespace['extract_feature']

    
    def test_feature(
        self,
        extractor: Callable,
        sample_df: pd.DataFrame,
        schema: Dict[str, str],
        reference_stats: Dict[str, Any],
        feature_name: str
    ) -> float:
        """
        Test a compiled feature on sample data.
        
        Returns:
            The computed feature value
            
        Raises:
            SandboxError: If feature computation fails or returns invalid value
        """
        try:
            result = extractor(sample_df, schema, reference_stats)
        except Exception as e:
            raise SandboxError(f"Runtime error in '{feature_name}': {e}")
        
        if not isinstance(result, (int, float, np.number)):
            raise SandboxError(f"Feature '{feature_name}' returned {type(result)}, expected numeric")
        
        if np.isnan(result) or np.isinf(result):
            raise SandboxError(f"Feature '{feature_name}' returned NaN or Inf")
        
        return float(result)
