"""Raw direct one-symbol USD-M source callback. No transport, source admission,
actual execution or database path selection. Actual host independently verifies
directory, latest generic rule lease, prelock, source and writer authority."""
from dataclasses import dataclass
import re
def need(x,r):
    if not x:raise ValueError(r)
@dataclass(frozen=True)
class DirectRoute:
    market_key:tuple
    source:str
    symbol:str
    stream:str
    parser:object
    strict_json:object
    def __post_init__(self):
        need(type(self.symbol)is str and re.fullmatch('[A-Z0-9]{1,30}USDT',self.symbol) and self.symbol not in ('BTCUSDT','ETHUSDT','SOLUSDT'),'PRODUCT')
        need(self.market_key==('UM',self.symbol) and self.stream==self.symbol.lower()+'@kline_1m' and self.source=='wss://fstream.binance.com/market/ws/'+self.stream,'DIRECT_ROUTE')
        need(callable(self.parser) and callable(self.strict_json),'PARSER')
    def validate(self,wire,rx_wall,rx_mono,cw,cn,index,lw):
        raw=self.strict_json(wire)
        need(type(raw)is dict and raw.get('s')==self.symbol and ('st' not in raw or type(raw['st'])is int and raw['st']==1),'PRODUCT_IDENTITY')
        row,strict=self.parser(self.symbol,wire,rx_wall,rx_mono,cw,cn,index,lw)
        if row is not None:
            need(type(row)is dict and row.get('payload')==raw and row.get('wire_text')==wire and 'combined_wire_text' not in row,'RAW_WIRE_CUSTODY')
        return row,strict
    def writer(self,journal,path,cn,cw,lw):
        return journal.Writer(path,cn,cw,lw,source=self.source,validator_fn=self.validate)
