"""
Data Loader - Loads contract file and market data
"""
import pandas as pd
import pickle
import re
from typing import Dict, Tuple, Optional
from pathlib import Path
from datetime import datetime


class DataLoader:
    """
    Loads contract mapping and market data
    """
    
    def __init__(self, contract_file: str = "Contract_File.csv",
                 market_data_file: str = "One_Day_Data_For_Simulaion.pkl"):
        """
        Initialize data loader
        
        Args:
            contract_file: Path to contract CSV file
            market_data_file: Path to market data pickle file
        """
        self.contract_file = Path(contract_file)
        self.market_data_file = Path(market_data_file)
        self.contract_df: pd.DataFrame = None
        self.market_data: Dict = None
        self.token_to_symbol: Dict[str, str] = {}
        self.symbol_to_token: Dict[str, str] = {}
        self.market_data_tokens: set = set()  # Set of tokens that have market data
    
    def load_contracts(self) -> pd.DataFrame:
        """
        Load contract file
        
        Returns:
            DataFrame with contract information
        """
        if not self.contract_file.exists():
            raise FileNotFoundError(f"Contract file not found: {self.contract_file}")
        
        self.contract_df = pd.read_csv(self.contract_file)
        print(f"Loaded {len(self.contract_df)} contracts")
        return self.contract_df
    
    def load_market_data(self) -> Dict:
        """
        Load market data from pickle file
        
        Returns:
            Dictionary with OHLC data
        """
        if not self.market_data_file.exists():
            raise FileNotFoundError(f"Market data file not found: {self.market_data_file}")
        
        with open(self.market_data_file, 'rb') as f:
            self.market_data = pickle.load(f)
        
        # Extract tokens that have market data
        close_data = self.market_data.get('Close', {})
        self.market_data_tokens = set(str(token) for token in close_data.keys())
        print(f"Loaded market data with keys: {list(self.market_data.keys())}")
        print(f"Found {len(self.market_data_tokens)} tokens with market data")
        return self.market_data
    
    def build_token_mapping(self, symbol_column: str = "Name",
                           token_column: str = "exchangeInstrumentID") -> Dict[str, str]:
        """
        Build token to symbol mapping
        
        For options (InstrumentType 2), uses Description column which contains
        full option name with strike (e.g., "NIFTY29DEC17000CE").
        For other instruments, uses Name column.
        
        Args:
            symbol_column: Column name for symbol (default "Name")
            token_column: Column name for token ID
            
        Returns:
            Dictionary mapping token -> symbol
        """
        if self.contract_df is None:
            self.load_contracts()
        
        self.token_to_symbol = {}
        self.symbol_to_token = {}
        
        for _, row in self.contract_df.iterrows():
            token = str(row[token_column])
            instrument_type = row.get('InstrumentType', 8)  # Default to 8 if not present
            
            # For options (InstrumentType 2), use Description which has full option name
            # e.g., "NIFTY29DEC17000CE" or "NIFTY29JUN33000PE"
            if instrument_type == 2:
                symbol = str(row.get('Description', row[symbol_column]))
            else:
                # For futures, stocks, etc., use Name column
                symbol = str(row[symbol_column])
            
            self.token_to_symbol[token] = symbol
            # Note: symbol_to_token will only store the last token for each symbol
            # This is fine for lookup, but we use token_to_symbol for the main mapping
        
        print(f"Built mapping for {len(self.token_to_symbol)} tokens")
        print(f"Sample option symbols: {[s for s in list(self.token_to_symbol.values())[:10] if 'CE' in s or 'PE' in s]}")
        return self.token_to_symbol
    
    def get_token_for_symbol(self, symbol: str) -> str:
        """Get token for a symbol"""
        if not self.symbol_to_token:
            self.build_token_mapping()
        return self.symbol_to_token.get(symbol)
    
    def get_symbol_for_token(self, token: str) -> str:
        """Get symbol for a token"""
        if not self.token_to_symbol:
            self.build_token_mapping()
        return self.token_to_symbol.get(token, f"TOKEN_{token}")
    
    def get_nifty_token(self) -> str:
        """Get token for NIFTY (try to find it)"""
        if self.contract_df is None:
            self.load_contracts()
        
        # Try to find NIFTY
        nifty_rows = self.contract_df[
            self.contract_df['Name'].str.contains('NIFTY', case=False, na=False)
        ]
        
        if len(nifty_rows) > 0:
            # Get first NIFTY token
            token = str(nifty_rows.iloc[0]['exchangeInstrumentID'])
            print(f"Found NIFTY token: {token}")
            return token
        
        # If not found, return a default token (first one in data)
        if self.market_data:
            tokens = list(self.market_data.get('Close', {}).keys())
            if tokens:
                return str(tokens[0])
        
        raise ValueError("NIFTY token not found")
    
    def find_option_symbol(self, base_symbol: str, strike: int, option_type: str, market_data_tokens: set = None) -> Optional[str]:
        """
        Find the actual option symbol from contract data, prioritizing closest future expiry
        that has market data available
        
        Args:
            base_symbol: Base symbol (e.g., "NIFTY")
            strike: Strike price (e.g., 25900)
            option_type: "CE" or "PE"
            market_data_tokens: Optional set of tokens that have market data available.
                               If provided, only options with these tokens will be considered.
            
        Returns:
            Actual option symbol (e.g., "NIFTY29DEC25900CE") or None if not found
            Returns the option with the closest future expiry date that has market data
        """
        if self.contract_df is None:
            self.load_contracts()
        
        # Build token mapping if not already built
        if not self.token_to_symbol:
            self.build_token_mapping()
        
        # Use market_data_tokens from instance if not provided
        if market_data_tokens is None:
            market_data_tokens = self.market_data_tokens
        
        # Search for options matching base symbol, strike, and option type
        base_upper = base_symbol.upper()
        option_type_upper = option_type.upper()
        strike_str = str(int(strike))
        
        # Filter for options (InstrumentType 2) matching the base symbol
        option_rows = self.contract_df[
            (self.contract_df['InstrumentType'] == 2) &
            (self.contract_df['Name'].str.upper() == base_upper)
        ]
        
        if len(option_rows) == 0:
            return None
        
        # Current date for filtering future expiries
        current_date = datetime.now()
        matching_options = []
        token_column = 'exchangeInstrumentID'
        
        # Check each option's Description to find matching strike and type
        for _, row in option_rows.iterrows():
            description = str(row.get('Description', ''))
            description_upper = description.upper()
            
            # Check if description contains base symbol, strike, and option type
            if (base_upper in description_upper and 
                strike_str in description_upper and 
                option_type_upper in description_upper):
                
                # Check if this token has market data (if market_data_tokens provided)
                token = str(row.get(token_column, ''))
                if market_data_tokens is not None and token not in market_data_tokens:
                    # Skip this option if it doesn't have market data
                    continue
                
                # Get expiry datetime
                expiry_str = row.get('ExpiryDatetime', '')
                expiry_dt = current_date  # Default to current date
                if expiry_str and pd.notna(expiry_str):
                    try:
                        expiry_dt = pd.to_datetime(expiry_str)
                    except (ValueError, TypeError):
                        expiry_dt = current_date
                
                # If market_data_tokens is provided, prioritize options with market data
                # even if they're expired (since we're using historical data)
                # Otherwise, only include future expiries
                if market_data_tokens is not None:
                    # If token has market data, include it regardless of expiry
                    # (for historical data replay, expiry doesn't matter)
                    matching_options.append({
                        'description': description,
                        'expiry': expiry_dt,
                        'token': token
                    })
                else:
                    # If not filtering by market data, only include future expiries
                    if expiry_dt > current_date:
                        matching_options.append({
                            'description': description,
                            'expiry': expiry_dt,
                            'token': token
                        })
        
        # If exact strike match not found, try to find closest strike match
        if not matching_options:
            for _, row in option_rows.iterrows():
                description = str(row.get('Description', ''))
                description_upper = description.upper()
                
                # Check if this token has market data (if market_data_tokens provided)
                token = str(row.get(token_column, ''))
                if market_data_tokens is not None and token not in market_data_tokens:
                    # Skip this option if it doesn't have market data
                    continue
                
                # Extract strike from description (look for numbers before CE/PE)
                # Pattern: base_symbol + numbers + CE/PE
                pattern = rf"{re.escape(base_upper)}(\d+)({option_type_upper})"
                match = re.search(pattern, description_upper)
                if match:
                    desc_strike = int(match.group(1))
                    # If strike is within 50 points, consider it a match
                    if abs(desc_strike - strike) <= 50:
                        # Get expiry datetime
                        expiry_str = row.get('ExpiryDatetime', '')
                        expiry_dt = current_date  # Default to current date
                        if expiry_str and pd.notna(expiry_str):
                            try:
                                expiry_dt = pd.to_datetime(expiry_str)
                            except (ValueError, TypeError):
                                expiry_dt = current_date
                        
                        # If market_data_tokens is provided, prioritize options with market data
                        # even if they're expired (since we're using historical data)
                        # Otherwise, only include future expiries
                        if market_data_tokens is not None:
                            # If token has market data, include it regardless of expiry
                            matching_options.append({
                                'description': description,
                                'expiry': expiry_dt,
                                'token': token
                            })
                        else:
                            # If not filtering by market data, only include future expiries
                            if expiry_dt > current_date:
                                matching_options.append({
                                    'description': description,
                                    'expiry': expiry_dt,
                                    'token': token
                                })
        
        if not matching_options:
            return None
        
        # Sort by expiry date (closest future expiry first)
        matching_options.sort(key=lambda x: x['expiry'])
        
        # Return the option with the closest future expiry
        return matching_options[0]['description']

