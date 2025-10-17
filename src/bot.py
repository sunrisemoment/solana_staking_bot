import time
import json
import schedule
from datetime import datetime
from src.wallet_manager import WalletManager
from src.validator_manager import ValidatorManager
from src.alert_system import AlertSystem
from src.solana_client import SolanaClient

class SolanaStakingBot:
    def __init__(self, config_path='config/config_mainnet.json'):
        self.load_config(config_path)
        self.wallet_manager = WalletManager(self.config)
        self.validator_manager = ValidatorManager(self.config)
        self.alert_system = AlertSystem(self.config)
        self.solana_client = SolanaClient(self.config, self.wallet_manager.keypair)
        
        # Initialize stats
        self.stats = {
            'total_balance': 0,
            'total_staked': 0,
            'available_balance': 0,
            'last_operation': None,
            'operations_count': 0,
            'start_time': datetime.now(),
            'total_staked_value': 0
        }
        
        self.dry_run = self.config.get('dry_run', True)
        
        print("🚀 Solana Staking Bot - READY")
        print(f"🌐 Network: {self.config.get('network', 'mainnet-beta')}")
        print(f"💰 Min Stake: {self.config['min_stake_amount']} SOL")
        print(f"🔧 Mode: {'DRY RUN' if self.dry_run else 'LIVE'}")

    def load_config(self, config_path):
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                self.config = json.load(f)
            print(f"✅ Configuration loaded from {config_path}")
        except Exception as e:
            print(f"❌ Error loading config: {e}")
            raise

    def update_wallet_stats(self):
        """Update wallet statistics"""
        try:
            wallet_info = self.wallet_manager.get_wallet_info()
            self.stats['total_balance'] = wallet_info['balance']
            self.stats['available_balance'] = wallet_info['available_balance']
            self.stats['total_staked'] = wallet_info['total_staked']
            self.stats['stake_accounts_count'] = wallet_info['stake_accounts_count']
            
            print(f"💰 Wallet Stats:")
            print(f"   Total Balance: {self.stats['total_balance']:.4f} SOL")
            print(f"   Staked: {self.stats['total_staked']:.4f} SOL")
            print(f"   Available: {self.stats['available_balance']:.4f} SOL")
            print(f"   Stake Accounts: {self.stats['stake_accounts_count']}")
            
        except Exception as e:
            print(f"Error updating wallet stats: {e}")

    def check_validators(self):
        """Check and display top validators"""
        try:
            validators = self.validator_manager.get_top_validators(5)
            print(f"🎯 Top {len(validators)} Validators:")
            
            for i, validator in enumerate(validators, 1):
                status = "✅" if not validator.get('delinquent', False) else "⚠️"
                print(f"   {i}. {validator['name']} {status}")
                print(f"      Commission: {validator['commission']}% | "
                      f"Score: {validator['score']} | "
                      f"APY: {validator['apy_estimate']:.1f}%")
                      
            return validators
        except Exception as e:
            print(f"Error checking validators: {e}")
            return []

    def execute_staking_operation(self, validators):
        """Execute or simulate staking operation"""
        available = self.stats['available_balance']
        min_stake = self.config['min_stake_amount']
        max_validators = self.config.get('max_validators_to_stake', 3)
        
        if available >= min_stake:
            print(f"🎯 Staking {available:.4f} SOL")
            
            # Distribute among top validators
            stake_per_validator = available / min(max_validators, len(validators))
            successful_stakes = 0
            
            for i, validator in enumerate(validators[:max_validators]):
                if self.dry_run:
                    # Simulate transaction
                    result = self.solana_client.simulate_stake_transaction(
                        stake_per_validator, 
                        validator['vote_pubkey']
                    )
                    if result['success']:
                        print(f"   📤 {validator['name']}: {stake_per_validator:.4f} SOL [SIMULATED]")
                        successful_stakes += 1
                else:
                    # Execute real transaction
                    try:
                        result = self.solana_client.create_stake_account(
                            stake_per_validator, 
                            validator['vote_pubkey']
                        )
                        if result['success']:
                            print(f"   ✅ {validator['name']}: {stake_per_validator:.4f} SOL [REAL]")
                            successful_stakes += 1
                            self.alert_system.send_alert(
                                f"Staked {stake_per_validator:.4f} SOL with {validator['name']}", 
                                "INFO"
                            )
                        else:
                            print(f"   ❌ {validator['name']}: Failed to stake")
                    except Exception as e:
                        print(f"   ❌ {validator['name']}: Error - {e}")
            
            if successful_stakes > 0 and not self.dry_run:
                self.alert_system.send_alert(
                    f"Successfully staked {available:.4f} SOL across {successful_stakes} validators", 
                    "INFO"
                )
                    
        else:
            print(f"⏳ Not enough to stake: {available:.4f} SOL (need {min_stake} SOL)")

    def run_operations(self):
        """Perform all operations"""
        print(f"\n{'='*70}")
        print(f"🤖 OPERATION - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🌐 Network: {self.config.get('network', 'mainnet-beta')}")
        print(f"🔧 Mode: {'DRY RUN' if self.dry_run else 'LIVE'}")
        print(f"{'='*70}")
        
        # Update wallet stats
        self.update_wallet_stats()
        
        # Check network health
        network_info = self.wallet_manager.get_network_info()
        print(f"📡 Network: {network_info.get('version', {}).get('solana-core', 'Unknown')}")
        print(f"📍 Slot: {network_info.get('current_slot', 0)}")
        
        # Check validators
        validators = self.check_validators()
        
        # Execute staking
        self.execute_staking_operation(validators)
        
        # Update operation count
        self.stats['operations_count'] += 1
        self.stats['last_operation'] = datetime.now()
        
        mode_text = "simulation" if self.dry_run else "LIVE"
        print(f"✅ Operation #{self.stats['operations_count']} completed ({mode_text})\n")
        
        return len(validators)

    def send_status_report(self, validators_count):
        """Send status report"""
        wallet_info = self.wallet_manager.get_wallet_info()
        
        report = f"""
📊 **Staking Report**

💰 **Wallet Overview:**
   • Address: {wallet_info['public_key'][:8]}...{wallet_info['public_key'][-8:]}
   • Total Balance: {wallet_info['balance']:.4f} SOL
   • Staked: {wallet_info['total_staked']:.4f} SOL
   • Available: {wallet_info['available_balance']:.4f} SOL
   • Accounts: {wallet_info['stake_accounts_count']}

🎯 **Network Status:**
   • Mode: {'🔴 LIVE' if not self.dry_run else '🧪 Dry Run'}
   • Validators Monitored: {validators_count}
   • Operations: {self.stats['operations_count']}

💡 **Recommendations:**
   • {'🟢 Ready to stake' if wallet_info['available_balance'] >= self.config['min_stake_amount'] else '🟡 Waiting for funds'}
   • Reserve: {wallet_info['stake_reserve']} SOL
   • Next check: {self.config['check_interval'] // 60} minutes
        """
        
        self.alert_system.send_alert(report, "INFO")

    def run_monitor(self):
        """Run monitoring"""
        print("🚀 Starting Monitoring...")
        print(f"🔧 Mode: {'DRY RUN' if self.dry_run else 'LIVE'}")
        print(f"⏰ Check interval: {self.config['check_interval'] // 60} minutes")
        print("Press Ctrl+C to stop\n")
        
        # Initial alert
        mode_text = "DRY RUN" if self.dry_run else "LIVE"
        self.alert_system.send_alert(f"🤖 Solana Staking Bot started - {mode_text}", "INFO")
        
        # Run immediately
        validators_count = self.run_operations()
        self.send_status_report(validators_count)
        
        # Schedule regular checks
        check_interval = self.config.get('check_interval', 3600)
        schedule.every(check_interval).seconds.do(lambda: self.run_operations())
        schedule.every(6).hours.do(lambda: self.send_status_report(validators_count))
        
        # Health checks
        health_interval = self.config.get('health_check_interval', 300)
        schedule.every(health_interval).seconds.do(self.health_check)
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(30)
                
        except KeyboardInterrupt:
            print("\n🛑 Bot stopped by user")
            runtime = datetime.now() - self.stats['start_time']
            self.alert_system.send_alert(
                f"Bot stopped after {runtime}\n"
                f"Total operations: {self.stats['operations_count']}\n"
                f"Final balance: {self.stats['total_balance']:.4f} SOL", 
                "INFO"
            )

    def health_check(self):
        """Perform health check"""
        try:
            balance = self.wallet_manager.get_balance()
            network_info = self.wallet_manager.get_network_info()
            
            if balance > 0 and network_info.get('connected', False):
                print(f"❤️ Health check OK - Balance: {balance:.4f} SOL")
            else:
                self.alert_system.send_alert("Health check failed - check connection", "WARNING")
                
        except Exception as e:
            print(f"Health check error: {e}")

def main():
    """Main entry point"""
    try:
        print("🔐 Solana Staking Bot v2.0")
        print("📦 Optimized for performance")
        print("🌐 Using: solana==0.36.9, solders==0.26.0")
        
        # Choose configuration
        import sys
        if len(sys.argv) > 1 and sys.argv[1] == 'devnet':
            config_path = 'config/config_devnet.json'
            print("🔬 Running on DEVNET (testing)")
        else:
            config_path = 'config/config_mainnet.json'
            print("🌍 Running on MAINNET (real funds)")
            
        bot = SolanaStakingBot(config_path)
        bot.run_monitor()
        
    except Exception as e:
        print(f"❌ Failed to start bot: {e}")
        print("\n💡 Tips:")
        print("   1. Use a dedicated staking wallet")
        print("   2. Start with small amounts")
        print("   3. Monitor transactions carefully")
        print("   4. Keep your private key secure")

if __name__ == "__main__":
    main()