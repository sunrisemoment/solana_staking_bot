import requests
import json

class ValidatorManager:
    def __init__(self, config):
        self.config = config
        self.network = config.get('network', 'mainnet-beta')
        
    def get_validator_list(self):
        """Get validator data with fallback"""
        try:
            # Try Solana Foundation API first
            response = requests.get(
                'https://api.solana.foundation/validators',
                headers={'User-Agent': 'Solana-Staking-Bot/1.0'},
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'validators' in data:
                    return self._process_foundation_data(data)
                    
        except Exception as e:
            print(f"❌ Validator API failed: {e}")
            
        # Fallback to curated list
        return self._get_curated_validators()
    
    def _process_foundation_data(self, data):
        """Process validator data"""
        validators = []
        
        for validator in data.get('validators', []):
            try:
                vote_account = validator.get('voteAccount')
                if not vote_account:
                    continue
                    
                name = validator.get('name', 'Unknown').strip() or 'Unknown Validator'
                commission = validator.get('commission', 100)
                
                if commission > self.config.get('max_validator_commission', 10):
                    continue
                
                score = self._calculate_score(validator)
                
                if score >= self.config.get('min_validator_score', 75):
                    validators.append({
                        'vote_pubkey': vote_account,
                        'name': name[:25],
                        'commission': commission,
                        'score': score,
                        'apy_estimate': self._estimate_apy(validator),
                        'active_stake': validator.get('activeStake', 0),
                        'delinquent': validator.get('delinquent', False)
                    })
            except Exception as e:
                continue
        
        return sorted(validators, key=lambda x: x['score'], reverse=True)
    
    def _calculate_score(self, validator):
        """Calculate validator score"""
        score = 0
        
        # Commission (40% of score)
        commission = validator.get('commission', 100)
        commission_score = max(0, (10 - min(commission, 10)) * 4)
        score += commission_score
        
        # Performance (30% of score)
        if not validator.get('delinquent', True):
            score += 30
        
        # Stake distribution (20% of score)
        active_stake = validator.get('activeStake', 0) / 10**9
        if 100000 <= active_stake <= 5000000:
            score += 20
        elif active_stake > 5000000:
            score += 10
        
        # APY (10% of score)
        score += 10
        
        return min(100, score)
    
    def _estimate_apy(self, validator):
        """Estimate APY"""
        base_apy = 7.0
        commission = validator.get('commission', 10)
        estimated_apy = base_apy * (1 - commission/100)
        
        if not validator.get('delinquent', True):
            estimated_apy += 0.5
            
        return round(estimated_apy, 2)
    
    def _get_curated_validators(self):
        """Curated list of validators"""
        print("📋 Using curated validator list")
        return [
            {
                'vote_pubkey': 'CertusDeBmqN8ZawdkxK5kFGMwBXdudvWHYwtNgNhvLu',
                'name': 'Certus One',
                'commission': 5,
                'score': 95,
                'apy_estimate': 6.65,
                'active_stake': 5000000000000,
                'delinquent': False
            },
            {
                'vote_pubkey': 'ChorusmmK7i1AxXeiTtQgQZhQNiXYU84ULeaYF1EH15n',
                'name': 'Chorus One',
                'commission': 8,
                'score': 90,
                'apy_estimate': 6.44,
                'active_stake': 4500000000000,
                'delinquent': False
            },
            {
                'vote_pubkey': 'Everstake6aE5cVf7RcZq9kf6vgH8pWq6yHF6tY8NzWpZ',
                'name': 'Everstake',
                'commission': 7,
                'score': 92,
                'apy_estimate': 6.51,
                'active_stake': 4800000000000,
                'delinquent': False
            }
        ]
    
    def get_top_validators(self, count=10):
        """Get top N validators"""
        validators = self.get_validator_list()
        
        if self.network == 'mainnet-beta':
            validators = [v for v in validators if not v.get('delinquent', False)]
        
        return validators[:count]