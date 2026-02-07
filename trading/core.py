import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, Tuple, Dict, List, NamedTuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import time
import logging
from collections import deque
import json
import threading
import queue
import webbrowser
import random
import sys
import traceback
import os
import warnings
from sklearn.cluster import KMeans
from scipy import stats
from scipy.stats import pearsonr
import requests
import ccxt

# Logging configurado para SaaS
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - [%(tenant)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Detectar GPU automáticamente
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
logger.info(f"🖥️ Dispositivo detectado: {DEVICE}")

if DEVICE.type == "cuda":
    logger.info(f"🎮 GPU: {torch.cuda.get_device_name(0)}")
    logger.info(f"💾 Memoria GPU: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")

# ==================== CONFIGURACIÓN GLOBAL ====================
@dataclass
class TitansConfig:
    input_dim: int = 5
    hidden_dim: int = 256
    memory_dim: int = 512
    num_heads: int = 8
    window_size: int = 168
    symbol: str = 'BTC/USDT'
    timeframe: str = '1h'
    risk_per_trade: float = 0.02
    base_interval: int = 15
    use_mock_data: bool = False
    device: str = str(DEVICE)
    historical_data_path: str = "./btc_historical_data.parquet"
    cache_dir: str = "./titans_cache"

# ==================== SISTEMA DE MEMORIA HISTÓRICA ====================
class MarketRegime(NamedTuple):
    name: str
    probability: float
    recommended_action: str
    risk_level: str

class HistoricalPatternMemory(nn.Module):
    def __init__(self, hidden_dim: int, max_memories: int = 5000):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.max_memories = max_memories
        
        self.register_buffer('memory_keys', torch.randn(max_memories, hidden_dim) * 0.01)
        self.register_buffer('memory_values', torch.zeros(max_memories, 5))
        self.register_buffer('memory_age', torch.zeros(max_memories))
        self.register_buffer('memory_importance', torch.zeros(max_memories))
        
        self.output_proj = nn.Linear(hidden_dim, 5).to(DEVICE)
        self.memory_ptr = 0
        self.memory_filled = False
        
    def write(self, pattern: torch.Tensor, label: torch.Tensor, importance: float = 1.0):
        with torch.no_grad():
            idx = self.memory_ptr % self.max_memories
            self.memory_keys[idx] = F.normalize(pattern.view(-1), dim=0)
            
            if label.dim() == 0:
                label = torch.zeros(5, device=label.device)
            elif label.dim() == 1:
                if label.size(0) < 5:
                    padding = torch.zeros(5 - label.size(0), device=label.device)
                    label = torch.cat([label, padding])
                elif label.size(0) > 5:
                    label = label[:5]
            else:
                label = label.view(-1)[:5]
                
            self.memory_values[idx] = label
            self.memory_importance[idx] = importance
            self.memory_age[idx] = 0
            self.memory_ptr += 1
            if self.memory_ptr >= self.max_memories:
                self.memory_filled = True
            self.memory_age += 1
            
    def read(self, query: torch.Tensor, top_k: int = 5) -> Tuple[torch.Tensor, torch.Tensor]:
        device = query.device
        if self.memory_ptr == 0:
            return torch.zeros(5, device=device), torch.tensor(0.0, device=device)
        
        query_flat = query.view(-1)
        if query_flat.size(0) != self.hidden_dim:
            query_flat = F.linear(query_flat.unsqueeze(0), 
                                 torch.randn(self.hidden_dim, query_flat.size(0), device=device)*0.01)
            query_flat = query_flat.view(-1)
        
        query_norm = F.normalize(query_flat, dim=0)
        filled = self.max_memories if self.memory_filled else self.memory_ptr
        similarities = torch.matmul(self.memory_keys[:filled], query_norm)
        time_weight = torch.exp(-self.memory_age[:filled] / 1000)
        weighted_sim = similarities * self.memory_importance[:filled] * time_weight
        k = min(top_k, filled)
        values, indices = torch.topk(weighted_sim, k)
        retrieved_values = self.memory_values[indices]
        weights = F.softmax(values * 10, dim=0)
        context = torch.sum(retrieved_values * weights.unsqueeze(-1), dim=0)
        confidence = torch.sigmoid(values[0])
        
        if context.size(0) != 5:
            temp = torch.zeros(5, device=device)
            temp[:min(5, context.size(0))] = context[:min(5, context.size(0))]
            context = temp
            
        return context, confidence
    
    def consolidate(self):
        if self.memory_ptr < 100:
            return
        filled = self.max_memories if self.memory_filled else self.memory_ptr
        noise = torch.randn_like(self.memory_keys[:filled]) * 0.01
        self.memory_keys[:filled] = F.normalize(self.memory_keys[:filled] + noise, dim=1)

class MarketHistoryAnalyzer:
    def __init__(self, cache_path: str = "./btc_historical_data.parquet"):
        self.cache_path = cache_path
        self.data: Optional[pd.DataFrame] = None
        self.regime_stats = {}
        self.halving_dates = [
            pd.Timestamp('2012-11-28'),
            pd.Timestamp('2016-07-09'),
            pd.Timestamp('2020-05-11'),
            pd.Timestamp('2024-04-19')
        ]
        self.crashes = []
        self.bulls = []
        
    def fetch_or_load(self, force_refresh: bool = False) -> pd.DataFrame:
        if os.path.exists(self.cache_path) and not force_refresh:
            logger.info("📂 Cargando datos históricos desde caché...")
            self.data = pd.read_parquet(self.cache_path)
            logger.info(f"✅ Datos cargados: {len(self.data)} registros")
            return self.data
            
        logger.info("🌐 Descargando historial completo de Bitcoin (2010-2025)...")
        try:
            import yfinance as yf
            btc = yf.Ticker("BTC-USD")
            df = btc.history(start="2010-01-01", interval="1d")
            
            if df.empty or len(df) < 100:
                raise ValueError("Datos insuficientes")
                
        except Exception as e:
            logger.warning(f"yfinance falló: {e}, usando CCXT...")
            try:
                exchange = ccxt.binance({'enableRateLimit': True})
                since = exchange.parse8601('2010-01-01T00:00:00Z')
                ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1d', since=since, limit=1000)
                
                if len(ohlcv) < 1000:
                    raise ValueError("Datos limitados")
                    
                df = pd.DataFrame(ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                df.set_index('timestamp', inplace=True)
            except Exception as e2:
                logger.error(f"No se pudieron obtener datos: {e2}")
                df = self._generate_realistic_synthetic_data()
        
        self.data = self._enrich_data(df)
        self._detect_market_cycles()
        self.data.to_parquet(self.cache_path)
        return self.data
    
    def _generate_realistic_synthetic_data(self) -> pd.DataFrame:
        np.random.seed(42)
        start_date = pd.Timestamp('2010-08-01')
        end_date = pd.Timestamp.now()
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        n_days = len(dates)
        
        price = 0.1
        prices = []
        volumes = []
        
        for i in range(n_days):
            day_of_cycle = (i % (365 * 4)) / (365 * 4)
            trend = np.exp(i / 1000) * 0.1
            
            if day_of_cycle < 0.25:
                cycle_component = 1.0 + np.random.randn() * 0.02
            elif day_of_cycle < 0.5:
                cycle_component = 1.005 + np.random.randn() * 0.05
            elif day_of_cycle < 0.75:
                cycle_component = 0.998 + np.random.randn() * 0.03
            else:
                cycle_component = 0.995 + np.random.randn() * 0.04
            
            if random.random() < 0.002:
                cycle_component *= random.uniform(0.5, 0.8)
            if random.random() < 0.001:
                cycle_component *= random.uniform(1.2, 1.5)
            
            price *= cycle_component * trend * 0.9999
            price *= (1 + np.random.randn() * 0.03)
            prices.append(max(price, 0.01))
            volumes.append(random.uniform(100000, 10000000) * (1 + abs(np.random.randn())))
        
        df = pd.DataFrame({
            'Open': prices * (1 + np.random.randn(n_days) * 0.01),
            'High': [p * (1 + abs(np.random.randn()) * 0.05) for p in prices],
            'Low': [p * (1 - abs(np.random.randn()) * 0.05) for p in prices],
            'Close': prices,
            'Volume': volumes
        }, index=dates)
        
        return df
    
    def _enrich_data(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df['returns_1d'] = df['Close'].pct_change()
        df['returns_7d'] = df['Close'].pct_change(7)
        df['returns_30d'] = df['Close'].pct_change(30)
        df['volatility_7d'] = df['returns_1d'].rolling(7).std()
        df['volatility_30d'] = df['returns_1d'].rolling(30).std()
        
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']
        
        df['bb_ma'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['bb_high'] = df['bb_ma'] + (bb_std * 2)
        df['bb_low'] = df['bb_ma'] - (bb_std * 2)
        df['bb_position'] = (df['Close'] - df['bb_low']) / (df['bb_high'] - df['bb_low'])
        df['volume_ma'] = df['Volume'].rolling(20).mean()
        df['volume_ratio'] = df['Volume'] / df['volume_ma']
        df['lag_price'] = df['Close'].shift(1)
        df['price_momentum'] = df['Close'] / df['Close'].shift(7) - 1
        
        return df.dropna()
    
    def _detect_market_cycles(self):
        if self.data is None:
            return
            
        crashes = self.data[self.data['returns_7d'] < -0.30].index
        self.crashes = [(d, self.data.loc[d, 'Close']) for d in crashes]
        bulls = self.data[self.data['returns_30d'] > 1.0].index
        self.bulls = [(d, self.data.loc[d, 'Close']) for d in bulls]
        
        self.regime_stats = {
            'crash_7d_avg': self.data[self.data['returns_7d'] < -0.30]['returns_7d'].mean() if len(self.crashes) > 0 else 0,
            'pump_7d_avg': self.data[self.data['returns_7d'] > 0.50]['returns_7d'].mean() if len(self.bulls) > 0 else 0,
            'avg_volatility': self.data['volatility_30d'].mean(),
            'max_drawdown': (self.data['Close'] / self.data['Close'].cummax() - 1).min()
        }
    
    def get_current_regime(self, current_data: pd.DataFrame) -> MarketRegime:
        if len(current_data) < 30:
            return MarketRegime("unknown", 0.0, "hold", "medium")
        
        vol_current = current_data['close'].pct_change().rolling(7).std().iloc[-1]
        rsi_current = self._calculate_rsi(current_data['close'])
        mom_current = (current_data['close'].iloc[-1] / current_data['close'].iloc[-30] - 1)
        
        hist_vol = self.data['volatility_7d'].mean()
        hist_high_vol = self.data['volatility_7d'].quantile(0.9)
        
        if vol_current > hist_high_vol * 1.5 and mom_current < -0.2:
            return MarketRegime("capitulation", 0.9, "buy_aggressive", "high")
        elif mom_current > 0.5 and vol_current > hist_vol:
            return MarketRegime("euphoria", 0.85, "take_profits", "very_high")
        elif rsi_current < 30 and vol_current > hist_vol:
            return MarketRegime("accumulation", 0.8, "buy", "medium")
        elif rsi_current > 70:
            return MarketRegime("distribution", 0.75, "sell", "high")
        elif mom_current > 0.1:
            return MarketRegime("bull_trend", 0.7, "hold_long", "medium")
        elif mom_current < -0.1:
            return MarketRegime("bear_trend", 0.7, "hold_short", "medium")
        else:
            return MarketRegime("neutral", 0.5, "hold", "low")
    
    def find_similar_patterns(self, current_window: pd.DataFrame, top_n: int = 3) -> List[Dict]:
        if self.data is None or len(current_window) < 7:
            return []
        
        current_returns = current_window['close'].pct_change().dropna().values[-7:]
        if len(current_returns) < 7:
            return []
        
        similarities = []
        hist_returns = self.data['returns_1d'].values
        
        for i in range(len(hist_returns) - 7):
            hist_window = hist_returns[i:i+7]
            if np.std(hist_window) > 0:
                try:
                    corr, _ = pearsonr(current_returns, hist_window)
                    if not np.isnan(corr) and corr > 0.7:
                        future_return = (self.data['Close'].iloc[i+7] / self.data['Close'].iloc[i] - 1)
                        similarities.append({
                            'date': self.data.index[i],
                            'correlation': corr,
                            'future_7d_return': future_return,
                            'price_then': self.data['Close'].iloc[i]
                        })
                except:
                    continue
        
        similarities.sort(key=lambda x: x['correlation'], reverse=True)
        return similarities[:top_n]
    
    @staticmethod
    def _calculate_rsi(prices: pd.Series, window: int = 14) -> float:
        diff = prices.diff()
        gain = diff.where(diff > 0, 0).rolling(window=window).mean()
        loss = (-diff.where(diff < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi.iloc[-1] if not rsi.empty else 50

# ==================== MODELO TITANS ====================
class TitansMAC(nn.Module):
    def __init__(self, config: TitansConfig):
        super().__init__()
        self.config = config
        self.device = DEVICE
        
        self.input_proj = nn.Sequential(
            nn.Linear(config.input_dim, config.hidden_dim),
            nn.LayerNorm(config.hidden_dim),
            nn.GELU(),
            nn.Dropout(0.1)
        ).to(self.device)
        
        self.operative_memory = nn.LSTM(
            config.hidden_dim, 
            config.hidden_dim // 2, 
            num_layers=2, 
            batch_first=True,
            dropout=0.2
        ).to(self.device)
        
        self.attention = nn.MultiheadAttention(
            config.hidden_dim, 
            config.num_heads, 
            batch_first=True,
            device=self.device
        )
        
        self.norm1 = nn.LayerNorm(config.hidden_dim).to(self.device)
        self.norm2 = nn.LayerNorm(config.hidden_dim).to(self.device)
        
        self.historical_memory = HistoricalPatternMemory(config.hidden_dim)
        
        operative_total_dim = config.hidden_dim + (config.hidden_dim // 2)
        hist_encoded_dim = config.hidden_dim // 2
        mem_context_dim = 5
        total_decision_input = operative_total_dim + hist_encoded_dim + mem_context_dim
        
        self.hist_encoder = nn.Sequential(
            nn.Linear(5 + 32, config.hidden_dim // 2),
            nn.LayerNorm(config.hidden_dim // 2),
            nn.GELU()
        ).to(self.device)
        
        self.decision_head = nn.Sequential(
            nn.Linear(total_decision_input, 256),
            nn.LayerNorm(256),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.GELU(),
            nn.Linear(128, 3)
        ).to(self.device)
        
        self.interval_head = nn.Sequential(
            nn.Linear(config.hidden_dim + (config.hidden_dim // 2), 64),
            nn.ReLU(),
            nn.Linear(64, 3)
        ).to(self.device)
        
        self.confidence_head = nn.Sequential(
            nn.Linear(config.hidden_dim, 1),
            nn.Sigmoid()
        ).to(self.device)
        
        self.long_term_state = None
        
    def forward(self, x: torch.Tensor, hist_context: Optional[Dict] = None):
        B, N, _ = x.shape
        x = x.to(self.device)
        
        x_proj = self.input_proj(x)
        mem_out, _ = self.operative_memory(x_proj)
        operative_context = mem_out[:, -1, :]
        
        attn_out, _ = self.attention(x_proj, x_proj, x_proj)
        x_attended = self.norm1(x_proj + attn_out)
        recent_context = x_attended[:, -1, :]
        
        if operative_context.dim() == 1:
            operative_context = operative_context.unsqueeze(0)
        if recent_context.dim() == 1:
            recent_context = recent_context.unsqueeze(0)
        
        combined_operative = torch.cat([recent_context, operative_context], dim=-1)
        B = combined_operative.shape[0]
        
        hist_encoded = torch.zeros(B, self.config.hidden_dim // 2, device=self.device)
        mem_context = torch.zeros(B, 5, device=self.device)
        
        if hist_context and hist_context.get('regime_probs') is not None:
            try:
                regime_probs = torch.FloatTensor(hist_context['regime_probs']).to(self.device)
                if regime_probs.dim() == 1:
                    regime_probs = regime_probs.unsqueeze(0).expand(B, -1)
                
                metadata = torch.zeros(B, 32, device=self.device)
                hist_features = torch.cat([regime_probs, metadata], dim=-1)
                hist_encoded = self.hist_encoder(hist_features)
                
                mem_list = []
                for i in range(B):
                    ctx, conf = self.historical_memory.read(combined_operative[i])
                    if ctx.numel() == 5:
                        ctx = ctx.view(5)
                    else:
                        ctx_temp = torch.zeros(5, device=self.device)
                        ctx_temp[:min(5, ctx.numel())] = ctx.view(-1)[:min(5, ctx.numel())]
                        ctx = ctx_temp
                    mem_list.append(ctx)
                
                if mem_list:
                    mem_context = torch.stack(mem_list, dim=0)
                    
            except Exception as e:
                logger.debug(f"Error hist_context: {e}")
        
        decision_input = torch.cat([combined_operative, hist_encoded, mem_context], dim=-1)
        
        if decision_input.size(-1) != 517:
            if not hasattr(self, 'dim_adjuster'):
                self.dim_adjuster = nn.Linear(decision_input.size(-1), 517).to(self.device)
            decision_input = self.dim_adjuster(decision_input)
        
        actions = self.decision_head(decision_input)
        
        interval_input = torch.cat([recent_context, operative_context], dim=-1)
        interval_logits = self.interval_head(interval_input)
        interval_probs = F.softmax(interval_logits, dim=-1)
        interval_choice = torch.argmax(interval_probs, dim=-1)[0].item()
        chosen_interval = [15, 30, 60][interval_choice]
        
        confidence = self.confidence_head(recent_context).mean().item()
        surprise = torch.std(recent_context, dim=-1).mean()
        
        metadata = {
            'mem_confidence': 0.5 if (hist_context and hist_context.get('regime_probs')) else 0.0,
            'operative_state': torch.mean(torch.abs(operative_context)).item(),
            'historical_boost': hist_context.get('signal', 0) if hist_context else 0
        }
        
        return actions, surprise, chosen_interval, confidence, metadata

# ==================== DATA MANAGER ====================
class DataManager:
    def __init__(self, config: TitansConfig, history_analyzer: MarketHistoryAnalyzer):
        self.config = config
        self.exchange = None
        self.history = history_analyzer
        self.use_mock = config.use_mock_data
        self.last_price = 43000.0
        self.data_buffer = deque(maxlen=1000)
        
        if not self.use_mock:
            try:
                self.exchange = ccxt.binance({'enableRateLimit': True})
                self.exchange.load_markets()
                logger.info("✅ Conexión Binance establecida")
            except Exception as e:
                logger.warning(f"⚠️ Usando datos simulados: {e}")
                self.use_mock = True
        
    def fetch_recent(self, limit: int = 168) -> pd.DataFrame:
        if not self.use_mock and self.exchange:
            try:
                ohlcv = self.exchange.fetch_ohlcv(
                    self.config.symbol, 
                    self.config.timeframe, 
                    limit=limit
                )
                if ohlcv and len(ohlcv) > 0:
                    df = pd.DataFrame(
                        ohlcv, 
                        columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
                    )
                    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                    self.last_price = float(df['close'].iloc[-1])
                    self.data_buffer.extend(df.to_dict('records'))
                    return df
            except Exception as e:
                logger.debug(f"API error: {e}")
        
        return self._generate_mock(limit)
    
    def _generate_mock(self, limit: int) -> pd.DataFrame:
        end_time = datetime.now()
        freq = f"{self.config.timeframe.replace('h', '')}H" if 'h' in self.config.timeframe else '1H'
        timestamps = pd.date_range(end=end_time, periods=limit, freq=freq)
        
        returns = np.random.randn(limit) * 0.02
        if len(self.data_buffer) > 10:
            trend = (self.last_price - 40000) / 40000 * 0.001
            returns += trend
            
        prices = self.last_price * np.exp(np.cumsum(returns))
        
        df = pd.DataFrame({
            'timestamp': timestamps,
            'open': prices * (1 + np.random.randn(limit) * 0.001),
            'high': prices * (1 + abs(np.random.randn(limit)) * 0.005),
            'low': prices * (1 - abs(np.random.randn(limit)) * 0.005),
            'close': prices,
            'volume': np.random.uniform(100, 1000, limit)
        })
        
        self.last_price = float(prices[-1])
        return df
    
    def prepare_sequence(self, df: pd.DataFrame) -> Optional[torch.Tensor]:
        if len(df) < self.config.window_size:
            return None
            
        features = df[['open', 'high', 'low', 'close', 'volume']].values[-self.config.window_size:]
        mean = np.mean(features, axis=0)
        std = np.std(features, axis=0) + 1e-8
        normalized = (features - mean) / std
        
        return torch.FloatTensor(normalized).unsqueeze(0).to(DEVICE)
    
    def get_historical_context(self, df: pd.DataFrame) -> Dict:
        regime = self.history.get_current_regime(df)
        similar = self.history.find_similar_patterns(df)
        
        signal = 0
        if regime.name in ['capitulation', 'accumulation']:
            signal = 0.8
        elif regime.name in ['euphoria', 'distribution']:
            signal = -0.8
        elif regime.name == 'bull_trend':
            signal = 0.4
        elif regime.name == 'bear_trend':
            signal = -0.4
        
        if similar:
            avg_future = np.mean([s['future_7d_return'] for s in similar])
            signal = 0.7 * signal + 0.3 * np.sign(avg_future) * min(abs(avg_future) * 10, 1)
        
        return {
            'regime': regime.name,
            'regime_probs': [0.1, 0.2, 0.3, 0.2, 0.2],
            'signal': signal,
            'confidence': regime.probability,
            'recommendation': regime.recommended_action,
            'similar_patterns': similar,
            'embedding': None
        }

# ==================== BOT DE TRADING CON SAAS ====================
class TitansTradingBotSaaS:
    def __init__(self, tenant_config: SaaSConfig, config: Optional[TitansConfig] = None):
        self.tenant_config = tenant_config
        self.config = config or TitansConfig()
        self.running = False
        
        self.history_analyzer = MarketHistoryAnalyzer(self.config.historical_data_path)
        self.historical_loaded = False
        
        self.model = TitansMAC(self.config)
        self.data_manager = DataManager(self.config, self.history_analyzer)
        
        self.balance = get_config().DEFAULT_INITIAL_BALANCE
        self.initial_balance = self.balance
        self.position = 0
        self.entry_price = 0.0
        self.trades_history = []
        self.equity_curve = []
        self.current_interval = self.config.base_interval
        
        self.win_count = 0
        self.loss_count = 0
        self.total_pnl = 0.0
        self.max_drawdown = 0.0
        self.peak_balance = self.initial_balance
        
        self.stop_loss_price = 0.0
        self.take_profit_price = 0.0
        self.trailing_stop_price = 0.0
        self.entry_time = None
        self.max_daily_loss = -0.05
        self.daily_pnl = 0.0
        self.last_trade_date = datetime.now().date()
        self.cooldown_until = 0
        
        self.daily_trade_count = 0  # Para rate limiting por plan
        
        self._record_equity()
        
        # Cargar historia en background
        threading.Thread(target=self._load_historical, daemon=True).start()
        
    def _load_historical(self):
        try:
            self.history_analyzer.fetch_or_load()
            self.historical_loaded = True
            logger.info(f"[{self.tenant_config.tenant_id}] ✅ Memoria histórica lista")
        except Exception as e:
            logger.error(f"[{self.tenant_config.tenant_id}] ❌ Error cargando historia: {e}")
    
    def _record_equity(self):
        current_drawdown = (self.peak_balance - self.balance) / self.peak_balance if self.peak_balance > 0 else 0
        if current_drawdown > self.max_drawdown:
            self.max_drawdown = current_drawdown
            
        if self.balance > self.peak_balance:
            self.peak_balance = self.balance
            
        self.equity_curve.append({
            'time': datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
            'value': self.balance,
            'drawdown': current_drawdown * 100
        })
        
        if len(self.equity_curve) > 200:
            self.equity_curve.pop(0)
    
    def calculate_position_size(self, confidence: float, regime_risk: str) -> float:
        base_size = self.balance * self.config.risk_per_trade
        size = base_size * confidence
        
        risk_multipliers = {'low': 1.5, 'medium': 1.0, 'high': 0.6, 'very_high': 0.3}
        multiplier = risk_multipliers.get(regime_risk, 1.0)
        
        if regime_risk == 'high' and confidence > 0.8:
            multiplier = 2.0
            
        return min(size * multiplier, self.balance * 0.5)
    
    def check_rate_limits(self) -> bool:
        """Verifica límites del plan SaaS"""
        if self.daily_trade_count >= self.tenant_config.max_trades_per_day:
            logger.warning(f"[{self.tenant_config.tenant_id}] Límite diario alcanzado ({self.tenant_config.max_trades_per_day})")
            return False
        return True
    
    def predict_and_trade(self, df: pd.DataFrame, execute: bool = False) -> Dict:
        """Versión SaaS: execute=False solo genera señal, True ejecuta trade"""
        sequence = self.data_manager.prepare_sequence(df)
        if sequence is None:
            return None
            
        hist_context = None
        if self.historical_loaded:
            try:
                hist_context = self.data_manager.get_historical_context(df)
            except Exception as e:
                logger.debug(f"Error contexto histórico: {e}")
        
        actions, surprise, interval, confidence, metadata = self.model(sequence, hist_context=hist_context)
        
        current_price = float(df['close'].iloc[-1])
        current_time = time.time()
        
        # Reset diario
        today = datetime.now().date()
        if today != self.last_trade_date:
            self.daily_pnl = 0.0
            self.daily_trade_count = 0
            self.last_trade_date = today
        
        # Circuit breaker
        if self.daily_pnl < (self.initial_balance * self.max_daily_loss):
            if self.position > 0 and execute:
                return self._emergency_close(current_price, "daily_limit")
            return None
        
        # Stops
        if self.position > 0 and execute:
            if current_price > self.entry_price:
                potential_trailing = current_price * 0.97
                self.trailing_stop_price = max(self.trailing_stop_price, potential_trailing)
            
            active_stop = self.trailing_stop_price if self.trailing_stop_price > 0 else self.stop_loss_price
            if current_price <= active_stop:
                reason = "trailing_stop" if self.trailing_stop_price > 0 else "stop_loss"
                return self._emergency_close(current_price, reason)
        
        # Cooldown
        if current_time < self.cooldown_until:
            return None
        
        probs = F.softmax(actions, dim=-1)
        action_idx = torch.argmax(probs, dim=-1).item()
        action_names = ['HOLD', 'BUY', 'SELL']
        action_str = action_names[action_idx]
        
        # Override por contexto histórico
        if hist_context:
            hist_signal = hist_context.get('signal', 0)
            hist_conf = hist_context.get('confidence', 0)
            if abs(hist_signal) > 0.7 and hist_conf > 0.8 and action_idx == 0:
                action_str = 'BUY' if hist_signal > 0 else 'SELL'
        
        # Si no es ejecutable, retornar señal solo
        if not execute or action_str == 'HOLD':
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'tenant_id': self.tenant_config.tenant_id,
                'price': current_price,
                'signal': action_str,
                'confidence': confidence,
                'regime': hist_context.get('regime', 'unknown') if hist_context else 'unknown',
                'historical_signal': hist_context.get('signal', 0) if hist_context else 0,
                'interval': interval,
                'executed': False
            }
        
        # Verificar rate limits antes de ejecutar
        if not self.check_rate_limits():
            return {
                'error': 'RATE_LIMIT_EXCEEDED',
                'message': f'Límite de {self.tenant_config.max_trades_per_day} trades/día alcanzado. Upgrade a PRO.',
                'signal': action_str
            }
        
        # Verificar permiso de trading real
        if not self.tenant_config.enable_live_trading:
            return {
                'error': 'UPGRADE_REQUIRED',
                'message': 'Trading real requiere plan PRO. Modo paper activo.',
                'signal': action_str,
                'simulated': True
            }
        
        # Ejecutar trade (tu lógica original)
        trade_executed = False
        pnl = 0.0
        
        if action_str == 'BUY':
            risk_level = hist_context.get('recommendation', '').split('_')[-1] if hist_context else 'medium'
            base_position_size = self.calculate_position_size(confidence, risk_level)
            
            if self.position == 0 and confidence > 0.6:
                commission = base_position_size * 0.001
                self.daily_pnl -= commission
                
                self.position = base_position_size / current_price
                self.entry_price = current_price
                self.entry_time = datetime.now()
                self.stop_loss_price = current_price * 0.97
                self.trailing_stop_price = 0.0
                trade_executed = True
                self.daily_trade_count += 1
                
            elif self.position > 0:
                drawdown = (current_price - self.entry_price) / self.entry_price
                if drawdown < -0.05 and confidence > 0.8:
                    add_dollars = base_position_size * 0.5
                    commission = add_dollars * 0.001
                    self.daily_pnl -= commission
                    
                    add_shares = add_dollars / current_price
                    old_shares = self.position
                    old_cost = self.entry_price * old_shares
                    new_cost = current_price * add_shares
                    
                    self.position += add_shares
                    self.entry_price = (old_cost + new_cost) / self.position
                    trade_executed = True
                    self.daily_trade_count += 1
        
        elif action_str == 'SELL' and self.position > 0:
            exit_value = current_price * self.position
            commission = exit_value * 0.001
            
            gross_pnl = (current_price - self.entry_price) * self.position
            pnl = gross_pnl - commission
            
            self.balance += gross_pnl
            self.daily_pnl += pnl
            self.total_pnl += gross_pnl
            
            if gross_pnl > 0:
                self.win_count += 1
            else:
                self.loss_count += 1
            
            # Track high confidence wins para billing
            was_profitable = gross_pnl > 0
            high_conf = confidence > 0.8
            
            self.position = 0
            self.stop_loss_price = 0.0
            self.trailing_stop_price = 0.0
            trade_executed = True
            self.daily_trade_count += 1
        
        if trade_executed:
            self.cooldown_until = current_time + 30
        
        self._record_equity()
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'tenant_id': self.tenant_config.tenant_id,
            'price': current_price,
            'action': action_str,
            'signal': action_str,
            'confidence': confidence,
            'pnl': pnl,
            'executed': trade_executed,
            'balance': self.balance,
            'position': self.position,
            'regime': hist_context.get('regime', 'unknown') if hist_context else 'unknown',
            'historical_signal': hist_context.get('signal', 0) if hist_context else 0,
            'interval': interval,
            'trade_id': generate_uuid() if trade_executed else None,
            'high_confidence_win': (action_str == 'SELL' and pnl > 0 and confidence > 0.8)
        }
    
    def _emergency_close(self, current_price: float, reason: str) -> Dict:
        """Cierra posición por stop loss"""
        if self.position <= 0:
            return None
            
        exit_value = current_price * self.position
        gross_pnl = (current_price - self.entry_price) * self.position
        commission = exit_value * 0.001
        pnl = gross_pnl - commission
        
        self.balance += gross_pnl
        self.daily_pnl += pnl
        self.total_pnl += gross_pnl
        
        if gross_pnl > 0:
            self.win_count += 1
        else:
            self.loss_count += 1
        
        self.position = 0
        self.stop_loss_price = 0.0
        self.trailing_stop_price = 0.0
        
        self._record_equity()
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'tenant_id': self.tenant_config.tenant_id,
            'price': current_price,
            'action': 'SELL',
            'signal': 'SELL',
            'reason': reason,
            'pnl': pnl,
            'executed': True,
            'balance': self.balance,
            'position': 0,
            'emergency': True
        }
    
    def get_metrics(self) -> Dict:
        total_trades = self.win_count + self.loss_count
        win_rate = (self.win_count / total_trades * 100) if total_trades > 0 else 0
        
        gross_profit = sum([t.get('pnl', 0) for t in self.trades_history if t.get('pnl', 0) > 0])
        gross_loss = abs(sum([t.get('pnl', 0) for t in self.trades_history if t.get('pnl', 0) < 0]))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        return {
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'total_trades': total_trades,
            'current_drawdown': self.max_drawdown * 100,
            'balance': self.balance,
            'total_pnl': self.balance - self.initial_balance,
            'historical_ready': self.historical_loaded,
            'daily_trades_used': self.daily_trade_count,
            'daily_trades_limit': self.tenant_config.max_trades_per_day,
            'plan': self.tenant_config.plan.value
        }