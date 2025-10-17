import os
import json
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.api import Client
from solana.rpc.commitment import Confirmed
from solana.rpc.types import MemcmpOpts
from dotenv import load_dotenv

load_dotenv()

class WalletManager:
    def __init__(self, config):
        self.config = config
        self.network = config.get('network', 'mainnet-beta')
        self.client = Client(config['rpc_url'])
        self.keypair = self.load_wallet()
        self.stake_reserve = config.get('stake_reserve_amount', 0.05)
        
    def load_wallet(self):
        """Load wallet from private key"""
        private_key = os.getenv('PRIVATE_KEY')
        if not private_key:
            raise ValueError("PRIVATE_KEY not found in environment variables")
        
        # Security warning for mainnet
        if self.network == 'mainnet-beta':
            print("🔴 🔴 🔴 MAINNET WARNING 🔴 🔴 🔴")
            print("You are using REAL SOL on MAINNET!")
            print("Ensure this is a dedicated staking wallet with limited funds")
        
        try:
            # Handle both JSON array and base58 string formats
            if private_key.startswith('['):
                # JSON array format
                key_bytes = json.loads(private_key)
                if len(key_bytes) == 64:
                    key_bytes = key_bytes[:32]  # Take first 32 bytes if 64 provided
                keypair = Keypair.from_bytes(bytes(key_bytes))
            else:
                # Base58 string format
                keypair = Keypair.from_base58_string(private_key)
                
            print(f"✅ Wallet loaded: {keypair.pubkey()}")
            print(f"🌐 Network: {self.network}")
            return keypair
            
        except Exception as e:
            raise ValueError(f"Invalid private key format: {e}")
    
    def get_balance(self):
        """Get SOL balance"""
        try:
            balance_response = self.client.get_balance(self.keypair.pubkey(), commitment=Confirmed)
            if hasattr(balance_response, 'value'):
                return balance_response.value / 10**9
            elif isinstance(balance_response, dict) and 'result' in balance_response:
                return balance_response['result']['value'] / 10**9
            else:
                return 0
        except Exception as e:
            print(f"Error getting balance: {e}")
            return 0
    
    def get_stake_accounts(self):
        """Get all stake accounts for wallet"""
        try:
            response = self.client.get_program_accounts(
                Pubkey.from_string("Stake11111111111111111111111111111111111111"),
                commitment=Confirmed,
                encoding="jsonParsed",
                filters=[
                    MemcmpOpts(
                        offset=12,
                        bytes=str(self.keypair.pubkey())
                    )
                ]
            )
            
            stake_accounts = []
            
            if hasattr(response, 'value'):
                accounts = response.value
            else:
                accounts = []
            
            for account in accounts:
                try:
                    # Simplified stake account parsing
                    # In production, you'd properly parse the stake account data
                    stake_accounts.append({
                        'pubkey': str(account.pubkey),
                        'stake_amount': 1.0,  # Placeholder
                        'delegated_to': 'Unknown'
                    })
                except Exception:
                    continue
                    
            return stake_accounts
            
        except Exception as e:
            print(f"Error getting stake accounts: {e}")
            return []
    
    def get_total_staked(self):
        """Get total staked SOL amount"""
        stake_accounts = self.get_stake_accounts()
        return len(stake_accounts)  # Placeholder

    def get_available_balance(self):
        """Get available balance for staking (excluding reserve)"""
        total_balance = self.get_balance()
        available = total_balance - self.stake_reserve
        return max(0, available)
    
    def get_wallet_info(self):
        """Get comprehensive wallet information"""
        balance = self.get_balance()
        stake_accounts = self.get_stake_accounts()
        total_staked = self.get_total_staked()
        available = self.get_available_balance()
        
        return {
            'public_key': str(self.keypair.pubkey()),
            'balance': balance,
            'stake_accounts_count': len(stake_accounts),
            'total_staked': total_staked,
            'available_balance': available,
            'network': self.network,
            'stake_reserve': self.stake_reserve
        }
    
    def get_network_info(self):
        """Get network information"""
        try:
            version_response = self.client.get_version()
            slot_response = self.client.get_slot()
            
            def get_value(response):
                if hasattr(response, 'value'):
                    return response.value
                elif isinstance(response, dict) and 'result' in response:
                    return response['result']
                else:
                    return {}
            
            return {
                'version': get_value(version_response),
                'current_slot': get_value(slot_response) or 0,
                'network': self.network,
                'connected': True
            }
        except Exception as e:
            print(f"Error getting network info: {e}")
            return {'network': self.network, 'connected': False}