"""
XES Parser using PM4Py.
Handles .xes and .xes.gz files, converts to pandas DataFrame.
"""
import pm4py
import pandas as pd
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class XESParser:
    """Parse XES files into pandas DataFrames."""
    
    SUPPORTED_EXTENSIONS = {'.xes', '.xes.gz'}
    
    def __init__(self):
        self.log = None
        self.df: Optional[pd.DataFrame] = None
        
    def parse(self, file_path: str) -> pd.DataFrame:
        """
        Parse XES file and return DataFrame.
        
        Args:
            file_path: Path to .xes or .xes.gz file
            
        Returns:
            DataFrame with events
            
        Raises:
            ValueError: If file format not supported
            FileNotFoundError: If file doesn't exist
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        suffix = ''.join(path.suffixes[-2:]) if len(path.suffixes) >= 2 else path.suffix
        if suffix not in self.SUPPORTED_EXTENSIONS and path.suffix not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported format. Use: {self.SUPPORTED_EXTENSIONS}")
        
        logger.info(f"Parsing XES file: {file_path}")
        self.log = pm4py.read_xes(str(path))
        self.df = pm4py.convert_to_dataframe(self.log)
        logger.info(f"Parsed {len(self.df)} events")
        
        return self.df
    
    def get_log_attributes(self) -> dict:
        """Get log-level attributes if available."""
        if self.log is None:
            return {}
        return dict(self.log.attributes) if hasattr(self.log, 'attributes') else {}
