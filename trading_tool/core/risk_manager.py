"""
Risk Management Module
Calculates position sizes, risk/reward ratios
"""

from typing import Dict, Optional


class RiskManager:
    """Manages risk calculations for trading"""

    def __init__(self, account_balance: float = 1000.0, risk_percent: float = 2.0):
        self.account_balance = account_balance
        self.risk_percent = risk_percent

    def calculate_position_size(
        self, entry: float, stop_loss: float, asset_type: str = "crypto"
    ) -> Dict:
        """
        Calculate position size based on risk

        Args:
            entry: Entry price
            stop_loss: Stop loss price
            asset_type: 'crypto' or 'forex'

        Returns:
            Dict with position size details
        """
        risk_amount = (self.account_balance * self.risk_percent) / 100

        # Calculate pip/point value
        risk_per_unit = abs(entry - stop_loss)

        if risk_per_unit == 0:
            return {"position_size": 0, "risk_amount": 0, "risk_per_unit": 0}

        # Position size
        position_size = risk_amount / risk_per_unit

        return {
            "position_size": round(position_size, 4),
            "risk_amount": round(risk_amount, 2),
            "risk_per_unit": round(risk_per_unit, 2),
            "risk_percent": self.risk_percent,
        }

    def calculate_reward(
        self, entry: float, take_profit: float, position_size: float
    ) -> float:
        """Calculate potential reward"""
        reward = abs(take_profit - entry) * position_size
        return round(reward, 2)

    def calculate_rr_ratio(
        self, entry: float, stop_loss: float, take_profit: float
    ) -> float:
        """Calculate Risk/Reward ratio"""
        risk = abs(entry - stop_loss)
        reward = abs(take_profit - entry)

        if risk == 0:
            return 0

        rr_ratio = reward / risk
        return round(rr_ratio, 2)

    def validate_trade(self, signal: Dict) -> Dict:
        """
        Validate if a trade meets risk criteria

        Returns:
            Dict with validation results and position details
        """
        entry = signal["entry"]
        sl = signal["sl"]
        tp = signal["tp"]

        # Calculate position size
        pos_info = self.calculate_position_size(entry, sl)

        # Calculate R:R
        rr_ratio = self.calculate_rr_ratio(entry, sl, tp)

        # Calculate potential profit
        potential_profit = self.calculate_reward(entry, tp, pos_info["position_size"])

        # Validation
        valid = True
        reasons = []

        if rr_ratio < 1.5:
            valid = False
            reasons.append(f"Low R:R ratio: {rr_ratio}")

        if pos_info["risk_amount"] > self.account_balance * 0.05:  # Max 5% risk
            valid = False
            reasons.append("Risk too high")

        return {
            "valid": valid,
            "reasons": reasons,
            "position_size": pos_info["position_size"],
            "risk_amount": pos_info["risk_amount"],
            "potential_profit": potential_profit,
            "rr_ratio": rr_ratio,
        }

    def update_balance(self, new_balance: float):
        """Update account balance"""
        self.account_balance = new_balance

    def update_risk_percent(self, new_risk: float):
        """Update risk percentage"""
        self.risk_percent = max(0.5, min(5.0, new_risk))  # Clamp between 0.5% and 5%
