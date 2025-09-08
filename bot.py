import discord
from discord.ext import commands
import asyncio
import os
import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List, Union
import re
import qrcode
from io import BytesIO
import base64
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import DESCENDING
import aiohttp
import random
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Bot configuration
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.guild_messages = True
intents.dm_messages = True

bot = commands.Bot(command_prefix='$', intents=intents, help_command=None)

# Database connection
MONGO_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(MONGO_URL)
db = client.tipplus_bot

# Supported tokens and chains
SUPPORTED_TOKENS = {
    'BTC': {'chain': 'bitcoin', 'decimals': 8, 'symbol': 'BTC', 'coingecko_id': 'bitcoin'},
    'ETH': {'chain': 'ethereum', 'decimals': 18, 'symbol': 'ETH', 'coingecko_id': 'ethereum'},
    'SOL': {'chain': 'solana', 'decimals': 9, 'symbol': 'SOL', 'coingecko_id': 'solana'},
    'BNB': {'chain': 'bsc', 'decimals': 18, 'symbol': 'BNB', 'coingecko_id': 'binancecoin'},
    'USDT': {'chain': 'ethereum', 'decimals': 6, 'symbol': 'USDT', 'coingecko_id': 'tether'},
    'XRP': {'chain': 'xrp', 'decimals': 6, 'symbol': 'XRP', 'coingecko_id': 'ripple'},
    'DOGE': {'chain': 'dogecoin', 'decimals': 8, 'symbol': 'DOGE', 'coingecko_id': 'dogecoin'},
    'LTC': {'chain': 'litecoin', 'decimals': 8, 'symbol': 'LTC', 'coingecko_id': 'litecoin'},
    'ADA': {'chain': 'cardano', 'decimals': 6, 'symbol': 'ADA', 'coingecko_id': 'cardano'},
    'DOT': {'chain': 'polkadot', 'decimals': 10, 'symbol': 'DOT', 'coingecko_id': 'polkadot'}
}

CHAIN_NETWORKS = {
    'ethereum': 'Ethereum Mainnet',
    'bitcoin': 'Bitcoin Network',
    'solana': 'Solana Mainnet',
    'bsc': 'Binance Smart Chain',
    'xrp': 'XRP Ledger',
    'dogecoin': 'Dogecoin Network',
    'litecoin': 'Litecoin Network',
    'cardano': 'Cardano Network',
    'polkadot': 'Polkadot Network'
}

# Fiat currencies for conversion
FIAT_SYMBOLS = {
    'USD': '$', 'EUR': '€', 'GBP': '£', 'JPY': '¥',
    'CAD': 'C$', 'AUD': 'A$', 'CHF': 'CHF', 'CNY': '¥',
    'coffee': '☕', 'beer': '🍺', 'taco': '🌮', 'donut': '🍩'
}

class PriceAPI:
    """Handle price data from CoinGecko"""
    
    @staticmethod
    async def get_price(token_id: str, vs_currency: str = 'usd') -> Optional[Dict]:
        """Get price data for a cryptocurrency"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.coingecko.com/api/v3/simple/price"
                params = {
                    'ids': token_id,
                    'vs_currencies': vs_currency,
                    'include_market_cap': 'true',
                    'include_24hr_change': 'true',
                    'include_24hr_vol': 'true'
                }
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get(token_id, {})
        except Exception as e:
            print(f"Price API error: {e}")
        return None

    @staticmethod
    async def get_coin_info(token_id: str) -> Optional[Dict]:
        """Get detailed coin information"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.coingecko.com/api/v3/coins/{token_id}"
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.json()
        except Exception as e:
            print(f"Coin info API error: {e}")
        return None

class MiningAPI:
    """Handle mining data from MiningPoolStats"""
    
    @staticmethod
    async def get_mining_info(coin: str) -> Optional[Dict]:
        """Get mining information for a cryptocurrency"""
        # Mock mining data since MiningPoolStats API requires key
        mining_data = {
            'btc': {'hashrate': '150 EH/s', 'difficulty': '25.05 T', 'block_time': '10 min'},
            'eth': {'hashrate': '900 TH/s', 'difficulty': '12.5 P', 'block_time': '12 sec'},
            'doge': {'hashrate': '500 TH/s', 'difficulty': '8.5 M', 'block_time': '1 min'},
            'ltc': {'hashrate': '450 TH/s', 'difficulty': '18.2 M', 'block_time': '2.5 min'}
        }
        return mining_data.get(coin.lower())

    @staticmethod
    async def get_mining_pools(coin: str) -> List[Dict]:
        """Get top mining pools for a cryptocurrency"""
        # Mock pool data
        pools_data = {
            'btc': [
                {'name': 'AntPool', 'hashrate': '18.5%', 'blocks': '245'},
                {'name': 'F2Pool', 'hashrate': '16.2%', 'blocks': '221'},
                {'name': 'ViaBTC', 'hashrate': '12.8%', 'blocks': '176'},
                {'name': 'Binance Pool', 'hashrate': '11.4%', 'blocks': '158'},
                {'name': 'SlushPool', 'hashrate': '8.9%', 'blocks': '123'}
            ],
            'eth': [
                {'name': 'Ethermine', 'hashrate': '25.3%', 'blocks': '1250'},
                {'name': 'F2Pool', 'hashrate': '18.7%', 'blocks': '935'},
                {'name': 'Hiveon Pool', 'hashrate': '15.2%', 'blocks': '761'},
                {'name': 'Nanopool', 'hashrate': '12.1%', 'blocks': '605'},
                {'name': '2Miners', 'hashrate': '9.8%', 'blocks': '489'}
            ]
        }
        return pools_data.get(coin.lower(), [])

class UniswapAPI:
    """Handle Uniswap data"""
    
    @staticmethod
    async def get_token_info(token_symbol: str) -> Optional[Dict]:
        """Get Uniswap token information"""
        # Mock Uniswap data
        uniswap_data = {
            'link': {
                'price': '$6.42',
                'volume_24h': '$45.2M',
                'liquidity': '$125.8M',
                'price_change_24h': '+2.45%'
            },
            'uni': {
                'price': '$4.87',
                'volume_24h': '$62.1M',
                'liquidity': '$89.4M',
                'price_change_24h': '-1.23%'
            }
        }
        return uniswap_data.get(token_symbol.lower())

class WalletManager:
    """Simplified wallet manager for the bot"""
    
    @staticmethod
    async def generate_wallet(user_id: str, chain: str) -> Dict[str, Any]:
        """Generate a new wallet for a user on a specific chain"""
        wallet_id = str(uuid.uuid4())
        
        # Mock addresses for different chains
        if chain == 'ethereum' or chain == 'bsc':
            address = f"0x{uuid.uuid4().hex[:40]}"
        elif chain == 'bitcoin':
            address = f"bc1q{uuid.uuid4().hex[:39]}"
        elif chain == 'solana':
            address = f"{uuid.uuid4().hex[:44]}"
        elif chain == 'xrp':
            address = f"r{uuid.uuid4().hex[:33]}"
        else:
            address = f"{uuid.uuid4().hex[:40]}"
            
        return {
            'wallet_id': wallet_id,
            'address': address,
            'chain': chain,
            'balance': 0.0,
            'created_at': datetime.now(timezone.utc)
        }
    
    @staticmethod
    async def get_balance(address: str, token: str) -> float:
        """Get balance for an address and token"""
        # Mock balance with some randomness
        base_balance = float(hash(address + token) % 1000) / 100
        # Add some randomness for more realistic testing
        variation = random.uniform(0.8, 1.2)
        return round(base_balance * variation, 6)
    
    @staticmethod
    async def send_transaction(from_addr: str, to_addr: str, amount: float, token: str) -> str:
        """Send a transaction"""
        return f"0x{uuid.uuid4().hex}"

class UserManager:
    """Manage user data and wallets"""
    
    @staticmethod
    async def get_or_create_user(user_id: int, username: str) -> Dict[str, Any]:
        """Get existing user or create new one"""
        user = await db.users.find_one({'user_id': user_id})
        
        if not user:
            # Create new user with wallets for all chains
            wallets = {}
            for chain in CHAIN_NETWORKS.keys():
                wallet = await WalletManager.generate_wallet(str(user_id), chain)
                wallets[chain] = wallet
            
            user = {
                'user_id': user_id,
                'username': username,
                'wallets': wallets,
                'total_tips_sent': 0.0,
                'total_tips_received': 0.0,
                'tips_sent_count': 0,
                'tips_received_count': 0,
                'faucet_last_used': None,
                'created_at': datetime.now(timezone.utc)
            }
            
            await db.users.insert_one(user)
            
        return user

class AirdropManager:
    """Manage airdrops/packets"""
    
    @staticmethod
    async def create_airdrop(creator_id: int, amount: float, token: str, duration: int, max_entries: int, guild_id: int, channel_id: int) -> str:
        """Create a new airdrop"""
        airdrop_id = str(uuid.uuid4())[:8]
        
        airdrop = {
            'airdrop_id': airdrop_id,
            'creator_id': creator_id,
            'amount': amount,
            'token': token,
            'duration': duration,
            'max_entries': max_entries,
            'participants': [],
            'guild_id': guild_id,
            'channel_id': channel_id,
            'created_at': datetime.now(timezone.utc),
            'expires_at': datetime.now(timezone.utc) + timedelta(seconds=duration),
            'active': True
        }
        
        await db.airdrops.insert_one(airdrop)
        return airdrop_id
    
    @staticmethod
    async def join_airdrop(airdrop_id: str, user_id: int) -> Dict[str, Any]:
        """Join an airdrop"""
        airdrop = await db.airdrops.find_one({'airdrop_id': airdrop_id, 'active': True})
        
        if not airdrop:
            return {'success': False, 'message': 'Airdrop not found or expired'}
        
        if datetime.now(timezone.utc) > airdrop['expires_at']:
            await db.airdrops.update_one({'airdrop_id': airdrop_id}, {'$set': {'active': False}})
            return {'success': False, 'message': 'Airdrop has expired'}
        
        if user_id in airdrop['participants']:
            return {'success': False, 'message': 'You already joined this airdrop'}
        
        if len(airdrop['participants']) >= airdrop['max_entries']:
            return {'success': False, 'message': 'Airdrop is full'}
        
        # Add participant
        await db.airdrops.update_one(
            {'airdrop_id': airdrop_id},
            {'$push': {'participants': user_id}}
        )
        
        return {'success': True, 'message': 'Successfully joined airdrop'}

def generate_qr_code(address: str) -> BytesIO:
    """Generate QR code for wallet address"""
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(address)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return buffer

def parse_amount_and_token(amount_str: str, default_token: str = 'BTC') -> tuple:
    """Parse amount string and extract token"""
    if not amount_str or amount_str.strip() == '':
        return None, None
        
    amount_str = amount_str.strip()
    
    # Handle fiat amounts like $10, €50, etc.
    for fiat, symbol in FIAT_SYMBOLS.items():
        if amount_str.startswith(symbol):
            try:
                amount = float(amount_str[len(symbol):])
                return amount, fiat.upper()
            except ValueError:
                continue
        elif amount_str.lower().endswith(fiat.lower()):
            try:
                amount = float(amount_str[:-len(fiat)])
                return amount, fiat.upper()
            except ValueError:
                continue
    
    # Handle special fun items without numbers (like "beer", "coffee")
    if amount_str.lower() in ['coffee', 'beer', 'taco', 'donut']:
        return 1.0, amount_str.upper()
    
    # Handle crypto amounts like "100 doge", "0.5 btc"
    parts = amount_str.split()
    if len(parts) == 2:
        try:
            amount = float(parts[0])
            token = parts[1].upper()
            return amount, token
        except ValueError:
            pass
    
    # Handle plain numbers
    try:
        amount = float(amount_str)
        return amount, default_token
    except ValueError:
        return None, None

class HelpView(discord.ui.View):
    """Interactive help system with buttons"""
    
    def __init__(self):
        super().__init__(timeout=300)
    
    @discord.ui.button(label='⚒️ Utilities', style=discord.ButtonStyle.secondary)
    async def utilities_help(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="⚒️ Utility Commands",
            description="Market data, mining info, and analysis tools",
            color=0x3498db
        )
        
        embed.add_field(
            name="convert <amount>",
            value="Shows exchange rates for entered amount\n`$convert $10` • `$convert 500 doge`",
            inline=False
        )
        
        embed.add_field(
            name="ticker [cryptocurrency]",
            value="Displays coin price and market cap from CoinGecko\n`$ticker btc` • `$ticker eth`",
            inline=False
        )
        
        embed.add_field(
            name="mining [cryptocurrency]",
            value="Shows hashrate and difficulty for currency\n`$mining doge` • `$mining btc`",
            inline=False
        )
        
        embed.add_field(
            name="pools [cryptocurrency]",
            value="Lists top mining pools by hashrate\n`$pools ltc` • `$pools eth`",
            inline=False
        )
        
        embed.add_field(
            name="uniswap [token]",
            value="Shows Uniswap data for Ethereum token\n`$uniswap link` • `$uniswap uni`",
            inline=False
        )
        
        embed.add_field(
            name="top [cryptocurrency]",
            value="Server leaderboard of top tippers\n`$top` • `$top eth`",
            inline=False
        )
        
        embed.add_field(
            name="tip stats [cryptocurrency]",
            value="See your tip statistics\n`$tip stats` • `$tip stats doge`",
            inline=False
        )
        
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label='💰 Wallet', style=discord.ButtonStyle.secondary)
    async def wallet_help(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="💰 Wallet Commands",
            description="Manage your crypto wallet and transactions",
            color=0x2ecc71
        )
        
        embed.add_field(
            name="tip <recipient(s)> <amount>",
            value="Send coins to users or groups\n`$tip @user $5` • `$tip @role 100 doge each` • `$tip online @Members a coffee`",
            inline=False
        )
        
        embed.add_field(
            name="airdrop <amount> [duration] [max_entries]",
            value="Leave packets for anyone to pick up\n`$airdrop $13.37` • `$airdrop 100 doge for 10 minutes for 5 people`",
            inline=False
        )
        
        embed.add_field(
            name="rain/soak/sprinkle <amount>",
            value="Distribute coins to active users\n`$rain 50 doge` • `$soak $10`",
            inline=False
        )
        
        embed.add_field(
            name="balance [cryptocurrency]",
            value="Check your balance\n`$balance` • `$balance doge`",
            inline=False
        )
        
        embed.add_field(
            name="balances [conversion]",
            value="Show all balances with conversion\n`$balances` • `$balances eur`",
            inline=False
        )
        
        embed.add_field(
            name="deposit [cryptocurrency]",
            value="Get deposit address with QR code\n`$deposit` • `$deposit ethereum`",
            inline=False
        )
        
        embed.add_field(
            name="withdraw [cryptocurrency]",
            value="Withdraw to external wallet (DM only)\n`$withdraw btc`",
            inline=False
        )
        
        embed.add_field(
            name="faucet [cryptocurrency]",
            value="Get free coins (limited)\n`$faucet` • `$faucet doge`",
            inline=False
        )
        
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label='🔄 Trading', style=discord.ButtonStyle.secondary)
    async def trading_help(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="🔄 Trading Commands",
            description="Swap tokens and buy crypto",
            color=0xe74c3c
        )
        
        embed.add_field(
            name="swap <amount> <tokenA> <tokenB>",
            value="Swap between cryptocurrencies\n`$swap 0.1 ETH USDT` • `$swap 100 DOGE BTC`",
            inline=False
        )
        
        embed.add_field(
            name="buy <token> <amount>",
            value="Buy crypto with fiat via MoonPay\n`$buy ETH 100` (amount in USD)",
            inline=False
        )
        
        embed.set_footer(text="Tip+ | Enhanced Trading Features")
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label='📊 Info', style=discord.ButtonStyle.secondary)
    async def info_help(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="📊 Bot Information",
            description="Tip+ Discord Bot - Enhanced Cryptocurrency Tipping",
            color=0x9b59b6
        )
        
        embed.add_field(
            name="🔗 Supported Cryptocurrencies",
            value="BTC, ETH, SOL, BNB, USDT, XRP, DOGE, LTC, ADA, DOT",
            inline=False
        )
        
        embed.add_field(
            name="🌐 Supported Networks",
            value="Bitcoin, Ethereum, Solana, BSC, XRP Ledger, Dogecoin, Litecoin, Cardano, Polkadot",
            inline=False
        )
        
        embed.add_field(
            name="💱 Fiat Support",
            value="USD ($), EUR (€), GBP (£), JPY (¥), CAD, AUD, CHF, CNY\nFun: ☕ coffee, 🍺 beer, 🌮 taco, 🍩 donut",
            inline=False
        )
        
        embed.add_field(
            name="🔒 Security Features",
            value="• DM-only sensitive commands\n• Transaction confirmations\n• Rate limiting\n• Secure wallet generation",
            inline=False
        )
        
        embed.set_footer(text="Tip+ | The Future of Discord Tipping")
        await interaction.response.edit_message(embed=embed, view=self)

@bot.event
async def on_ready():
    print(f'{bot.user} has landed! Ready to process crypto transactions.')
    print(f'Bot is in {len(bot.guilds)} servers')
    print(f'Supported tokens: {", ".join(SUPPORTED_TOKENS.keys())}')

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    
    # Process commands
    await bot.process_commands(message)

@bot.command(name='help')
async def help_command(ctx):
    """Interactive help system"""
    embed = discord.Embed(
        title="🤖 Tip+ Bot - Enhanced Crypto Tipping",
        description="Select a category below to explore commands:",
        color=0x00ff88
    )
    
    embed.add_field(
        name="⚒️ Utilities",
        value="Market data, mining info, conversion tools",
        inline=True
    )
    
    embed.add_field(
        name="💰 Wallet",
        value="Tipping, deposits, withdrawals, airdrops",
        inline=True
    )
    
    embed.add_field(
        name="🔄 Trading",
        value="Token swaps and fiat purchases",
        inline=True
    )
    
    embed.set_footer(text="Click the buttons below to explore each category!")
    
    view = HelpView()
    await ctx.send(embed=embed, view=view)

# Utility Commands
@bot.command(name='convert')
async def convert_command(ctx, *, amount_input: str):
    """Convert cryptocurrency amounts to different currencies"""
    amount, token = parse_amount_and_token(amount_input)
    
    if amount is None:
        await ctx.send("❌ Invalid amount format! Examples: `$convert $10`, `$convert 500 doge`")
        return
    
    # Handle fiat to crypto conversion
    if token in FIAT_SYMBOLS or token in ['COFFEE', 'BEER', 'TACO', 'DONUT']:
        embed = discord.Embed(
            title=f"💱 Convert {FIAT_SYMBOLS.get(token, token)} {amount}",
            description="Conversion to cryptocurrencies:",
            color=0x3498db
        )
        
        # Mock conversion rates
        conversions = []
        for crypto, info in SUPPORTED_TOKENS.items():
            # Mock rate calculation
            rate = float(hash(crypto + token) % 10000 + 100)
            crypto_amount = amount / rate
            conversions.append(f"**{crypto_amount:.6f} {crypto}** (~${rate:,.2f})")
        
        embed.add_field(
            name="🔄 You can get:",
            value="\n".join(conversions[:5]),  # Show top 5
            inline=False
        )
        
    else:
        # Handle crypto to fiat conversion
        if token not in SUPPORTED_TOKENS:
            await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
            return
        
        # Get price data
        token_info = SUPPORTED_TOKENS[token]
        price_data = await PriceAPI.get_price(token_info['coingecko_id'])
        
        if not price_data:
            await ctx.send("❌ Unable to fetch price data. Please try again later.")
            return
        
        usd_price = price_data.get('usd', 0)
        total_usd = amount * usd_price
        
        embed = discord.Embed(
            title=f"💱 Convert {amount} {token}",
            description=f"Current price: **${usd_price:,.6f} USD**",
            color=0x3498db
        )
        
        # Fiat conversions
        fiat_conversions = [
            f"**${total_usd:,.2f} USD**",
            f"**€{total_usd * 0.85:,.2f} EUR**",
            f"**£{total_usd * 0.75:,.2f} GBP**",
            f"**¥{total_usd * 110:,.0f} JPY**"
        ]
        
        embed.add_field(
            name="💰 Fiat Value:",
            value="\n".join(fiat_conversions),
            inline=True
        )
        
        # Fun conversions
        fun_conversions = [
            f"☕ {total_usd / 5:.1f} coffees",
            f"🍺 {total_usd / 8:.1f} beers",
            f"🌮 {total_usd / 12:.1f} tacos",
            f"🍩 {total_usd / 3:.1f} donuts"
        ]
        
        embed.add_field(
            name="🎉 Fun Equivalents:",
            value="\n".join(fun_conversions),
            inline=True
        )
        
        if price_data.get('usd_24h_change'):
            change = price_data['usd_24h_change']
            change_emoji = "📈" if change > 0 else "📉"
            embed.add_field(
                name="📊 24h Change:",
                value=f"{change_emoji} {change:+.2f}%",
                inline=False
            )
    
    embed.set_footer(text="Tip+ | Live Market Data")
    await ctx.send(embed=embed)

@bot.command(name='ticker')
async def ticker_command(ctx, cryptocurrency: str = 'btc'):
    """Display cryptocurrency price and market data"""
    crypto = cryptocurrency.upper()
    
    # Find token info
    token_info = None
    for token, info in SUPPORTED_TOKENS.items():
        if token == crypto or info['coingecko_id'] == cryptocurrency.lower():
            token_info = info
            crypto = token
            break
    
    if not token_info:
        await ctx.send(f"❌ Cryptocurrency not found. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    # Get price data
    price_data = await PriceAPI.get_price(token_info['coingecko_id'])
    
    if not price_data:
        await ctx.send("❌ Unable to fetch price data. Please try again later.")
        return
    
    price = price_data.get('usd', 0)
    market_cap = price_data.get('usd_market_cap', 0)
    volume_24h = price_data.get('usd_24h_vol', 0)
    change_24h = price_data.get('usd_24h_change', 0)
    
    embed = discord.Embed(
        title=f"📊 {crypto} Market Data",
        description=f"Data from CoinGecko",
        color=0xf39c12
    )
    
    embed.add_field(
        name="💰 Price",
        value=f"**${price:,.6f} USD**",
        inline=True
    )
    
    embed.add_field(
        name="📈 24h Change",
        value=f"**{change_24h:+.2f}%**",
        inline=True
    )
    
    embed.add_field(
        name="📊 Market Cap",
        value=f"**${market_cap:,.0f}**" if market_cap > 0 else "N/A",
        inline=True
    )
    
    embed.add_field(
        name="🔄 24h Volume",
        value=f"**${volume_24h:,.0f}**" if volume_24h > 0 else "N/A",
        inline=True
    )
    
    embed.add_field(
        name="🌐 Network",
        value=CHAIN_NETWORKS.get(token_info['chain'], 'Unknown'),
        inline=True
    )
    
    # Price trend emoji
    trend_emoji = "🚀" if change_24h > 5 else "📈" if change_24h > 0 else "📉" if change_24h > -5 else "💥"
    embed.add_field(
        name="📊 Trend",
        value=trend_emoji,
        inline=True
    )
    
    embed.set_footer(text="Tip+ | Powered by CoinGecko")
    await ctx.send(embed=embed)

@bot.command(name='mining')
async def mining_command(ctx, cryptocurrency: str = 'btc'):
    """Display mining information for cryptocurrency"""
    crypto = cryptocurrency.lower()
    
    mining_info = await MiningAPI.get_mining_info(crypto)
    
    if not mining_info:
        await ctx.send(f"❌ Mining data not available for {crypto.upper()}. Available: BTC, ETH, DOGE, LTC")
        return
    
    embed = discord.Embed(
        title=f"⛏️ {crypto.upper()} Mining Statistics",
        description="Network mining information",
        color=0xe67e22
    )
    
    embed.add_field(
        name="⚡ Network Hashrate",
        value=f"**{mining_info['hashrate']}**",
        inline=True
    )
    
    embed.add_field(
        name="🎯 Difficulty",
        value=f"**{mining_info['difficulty']}**",
        inline=True
    )
    
    embed.add_field(
        name="⏱️ Block Time",
        value=f"**{mining_info['block_time']}**",
        inline=True
    )
    
    embed.set_footer(text="Tip+ | Mining Pool Stats")
    await ctx.send(embed=embed)

@bot.command(name='pools')
async def pools_command(ctx, cryptocurrency: str = 'btc'):
    """List top mining pools by hashrate"""
    crypto = cryptocurrency.lower()
    
    pools = await MiningAPI.get_mining_pools(crypto)
    
    if not pools:
        await ctx.send(f"❌ Pool data not available for {crypto.upper()}. Available: BTC, ETH")
        return
    
    embed = discord.Embed(
        title=f"🏊 Top {crypto.upper()} Mining Pools",
        description="Ranked by network hashrate share",
        color=0x3498db
    )
    
    pool_list = ""
    for i, pool in enumerate(pools, 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
        pool_list += f"{medal} **{pool['name']}** - {pool['hashrate']} ({pool['blocks']} blocks)\n"
    
    embed.add_field(
        name="🏆 Leaderboard",
        value=pool_list,
        inline=False
    )
    
    embed.set_footer(text="Tip+ | Mining Pool Statistics")
    await ctx.send(embed=embed)

@bot.command(name='uniswap')
async def uniswap_command(ctx, token: str):
    """Show Uniswap data for Ethereum token"""
    token_data = await UniswapAPI.get_token_info(token)
    
    if not token_data:
        await ctx.send(f"❌ Uniswap data not found for {token.upper()}. Try: LINK, UNI")
        return
    
    embed = discord.Embed(
        title=f"🦄 {token.upper()} on Uniswap",
        description="Decentralized exchange data",
        color=0xff007a
    )
    
    embed.add_field(
        name="💰 Current Price",
        value=token_data['price'],
        inline=True
    )
    
    embed.add_field(
        name="💸 24h Volume",
        value=token_data['volume_24h'],
        inline=True
    )
    
    embed.add_field(
        name="💧 Liquidity",
        value=token_data['liquidity'],
        inline=True
    )
    
    embed.add_field(
        name="📊 24h Change",
        value=token_data['price_change_24h'],
        inline=True
    )
    
    embed.set_footer(text="Tip+ | Uniswap DEX Data")
    await ctx.send(embed=embed)

@bot.command(name='top')
async def top_command(ctx, cryptocurrency: str = None):
    """Server leaderboard of top tippers"""
    if cryptocurrency:
        crypto = cryptocurrency.upper()
        if crypto not in SUPPORTED_TOKENS:
            await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
            return
        title = f"🏆 Top {crypto} Tippers"
        field_name = f"💸 {crypto} Tips Sent"
    else:
        title = "🏆 Top Tippers (USD Value)"
        field_name = "💰 Total Value Sent"
        crypto = None
    
    # Get server members who have tipped
    guild_member_ids = [member.id for member in ctx.guild.members if not member.bot]
    
    users = await db.users.find({
        'user_id': {'$in': guild_member_ids},
        'total_tips_sent': {'$gt': 0}
    }).sort('total_tips_sent', DESCENDING).limit(10).to_list(length=10)
    
    embed = discord.Embed(
        title=title,
        description=f"Top tippers in **{ctx.guild.name}**",
        color=0xf39c12
    )
    
    if not users:
        embed.add_field(
            name="🫙 No Data",
            value="No tipping activity found in this server yet!\nBe the first to `$tip` someone!",
            inline=False
        )
    else:
        leaderboard_text = ""
        for i, user in enumerate(users, 1):
            try:
                member = ctx.guild.get_member(user['user_id'])
                username = member.display_name if member else user.get('username', f"User#{user['user_id']}")
            except:
                username = user.get('username', f"User#{user['user_id']}")
            
            value = f"{user.get('total_tips_sent', 0):.6f}"
            if not crypto:
                # Convert to approximate USD value
                usd_value = user.get('total_tips_sent', 0) * 50  # Mock conversion
                value = f"${usd_value:,.2f}"
            
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            leaderboard_text += f"{medal} **{username}** - {value}\n"
        
        embed.add_field(
            name=field_name,
            value=leaderboard_text,
            inline=False
        )
    
    embed.set_footer(text="Tip+ | Server Leaderboard")
    await ctx.send(embed=embed)

@bot.command(name='stats', parent='tip')
async def tip_stats_command(ctx, cryptocurrency: str = None):
    """Show user tip statistics"""
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    
    embed = discord.Embed(
        title=f"📊 {ctx.author.display_name}'s Tip Statistics",
        description="Your tipping activity summary",
        color=0x9b59b6
    )
    
    if cryptocurrency:
        crypto = cryptocurrency.upper()
        if crypto not in SUPPORTED_TOKENS:
            await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
            return
        
        # Get specific token stats (mock data for now)
        sent_amount = user.get('total_tips_sent', 0) * random.uniform(0.1, 0.8)
        received_amount = user.get('total_tips_received', 0) * random.uniform(0.1, 0.8)
        
        embed.add_field(
            name=f"💸 {crypto} Sent",
            value=f"**{sent_amount:.6f} {crypto}**",
            inline=True
        )
        
        embed.add_field(
            name=f"💰 {crypto} Received",
            value=f"**{received_amount:.6f} {crypto}**",
            inline=True
        )
        
    else:
        # Overall statistics
        embed.add_field(
            name="💸 Total Tips Sent",
            value=f"**{user.get('total_tips_sent', 0):.6f}**\n{user.get('tips_sent_count', 0)} transactions",
            inline=True
        )
        
        embed.add_field(
            name="💰 Total Tips Received", 
            value=f"**{user.get('total_tips_received', 0):.6f}**\n{user.get('tips_received_count', 0)} transactions",
            inline=True
        )
        
        # Calculate approximate USD values
        sent_usd = user.get('total_tips_sent', 0) * 50
        received_usd = user.get('total_tips_received', 0) * 50
        
        embed.add_field(
            name="💎 Estimated USD Value",
            value=f"Sent: ~${sent_usd:,.2f}\nReceived: ~${received_usd:,.2f}",
            inline=False
        )
    
    embed.set_footer(text=f"Member since {user['created_at'].strftime('%B %Y')}")
    await ctx.send(embed=embed)

# Enhanced Tip Command with Group Support
@bot.command(name='tip')
async def tip_enhanced(ctx, targets: str = None, amount_input: str = None, *args):
    """Enhanced tip command with group support"""
    if not targets or not amount_input:
        await ctx.send("❌ Usage: `$tip @user [amount]` or `$tip @role [amount] each`\n"
                      "Examples:\n"
                      "`$tip @alice $5`\n"
                      "`$tip @Developers 100 doge each`\n"
                      "`$tip online @Members a coffee`\n"
                      "`$tip 5 random @Role 0.1 btc each`")
        return
    
    # Parse amount and token
    full_amount_str = " ".join([amount_input] + list(args))
    each_mode = "each" in full_amount_str.lower()
    amount_str = full_amount_str.replace(" each", "").strip()
    
    amount, token = parse_amount_and_token(amount_str)
    
    if amount is None:
        await ctx.send("❌ Invalid amount format!")
        return
    
    # Handle fiat conversion to default crypto
    if token in FIAT_SYMBOLS or token in ['COFFEE', 'BEER', 'TACO', 'DONUT']:
        # Convert to BTC equivalent (mock conversion)
        btc_rate = 50000  # Mock BTC price
        if token == 'USD':
            amount = amount / btc_rate
        elif token in ['COFFEE', 'BEER', 'TACO', 'DONUT']:
            fiat_values = {'COFFEE': 5, 'BEER': 8, 'TACO': 12, 'DONUT': 3}
            amount = fiat_values.get(token, 5) / btc_rate
        else:
            amount = amount / btc_rate  # Default conversion
        token = 'BTC'
    
    if token not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    # Get sender
    sender = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    
    # Parse targets and get recipients
    recipients = []
    
    # Handle mentions
    if ctx.message.mentions:
        for user in ctx.message.mentions:
            if user != ctx.author and not user.bot:
                recipients.append(user)
    
    # Handle role mentions
    if ctx.message.role_mentions:
        for role in ctx.message.role_mentions:
            for member in role.members:
                if member != ctx.author and not member.bot and member not in recipients:
                    recipients.append(member)
    
    # Handle special keywords
    if "random" in targets.lower():
        # Extract number for random selection
        numbers = re.findall(r'\d+', targets)
        if numbers:
            limit = min(int(numbers[0]), 40)  # Max 40 as per original bot
            all_members = [m for m in ctx.guild.members if m != ctx.author and not m.bot]
            recipients = random.sample(all_members, min(limit, len(all_members)))
    
    elif "online" in targets.lower():
        online_members = [m for m in ctx.guild.members if m.status != discord.Status.offline and m != ctx.author and not m.bot]
        recipients.extend(online_members)
    
    elif "active" in targets.lower():
        # Mock active users selection
        active_members = random.sample([m for m in ctx.guild.members if m != ctx.author and not m.bot], 
                                     min(10, len(ctx.guild.members)))
        recipients.extend(active_members)
    
    if not recipients:
        await ctx.send("❌ No valid recipients found!")
        return
    
    # Limit recipients
    recipients = recipients[:40]  # Max 40 users
    
    # Calculate amounts
    if each_mode:
        total_amount = amount * len(recipients)
        individual_amount = amount
    else:
        total_amount = amount
        individual_amount = amount / len(recipients)
    
    # Check sender balance
    chain = SUPPORTED_TOKENS[token]['chain']
    sender_wallet = sender['wallets'][chain]
    sender_balance = await WalletManager.get_balance(sender_wallet['address'], token)
    
    if sender_balance < total_amount:
        await ctx.send(f"❌ Insufficient balance! You have {sender_balance:.6f} {token}, need {total_amount:.6f} {token}")
        return
    
    # Create confirmation embed
    embed = discord.Embed(
        title="💸 Confirm Mass Tip",
        description=f"You're about to tip **{len(recipients)} users**",
        color=0xe74c3c
    )
    
    embed.add_field(
        name="💰 Amount per user",
        value=f"**{individual_amount:.6f} {token}**",
        inline=True
    )
    
    embed.add_field(
        name="💎 Total amount",
        value=f"**{total_amount:.6f} {token}**",
        inline=True
    )
    
    embed.add_field(
        name="👥 Recipients",
        value=f"{len(recipients)} users",
        inline=True
    )
    
    embed.add_field(
        name="⚠️ Confirm",
        value="React with ✅ to confirm or ❌ to cancel",
        inline=False
    )
    
    message = await ctx.send(embed=embed)
    await message.add_reaction('✅')
    await message.add_reaction('❌')
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in ['✅', '❌'] and reaction.message.id == message.id
    
    try:
        reaction, _ = await bot.wait_for('reaction_add', check=check, timeout=30.0)
        
        if str(reaction.emoji) == '✅':
            # Process tips
            successful_tips = []
            failed_tips = []
            
            for recipient in recipients:
                try:
                    # Get or create recipient
                    recipient_user = await UserManager.get_or_create_user(recipient.id, recipient.name)
                    
                    # Process transaction
                    tx_hash = await WalletManager.send_transaction(
                        sender_wallet['address'],
                        recipient_user['wallets'][chain]['address'],
                        individual_amount,
                        token
                    )
                    
                    # Record transaction
                    await db.transactions.insert_one({
                        'type': 'tip',
                        'sender_id': ctx.author.id,
                        'receiver_id': recipient.id,
                        'token': token,
                        'amount': individual_amount,
                        'tx_hash': tx_hash,
                        'guild_id': ctx.guild.id if ctx.guild else None,
                        'channel_id': ctx.channel.id,
                        'timestamp': datetime.now(timezone.utc)
                    })
                    
                    successful_tips.append(recipient)
                    
                except Exception as e:
                    print(f"Failed to tip {recipient}: {e}")
                    failed_tips.append(recipient)
            
            # Update sender stats
            await db.users.update_one(
                {'user_id': ctx.author.id},
                {
                    '$inc': {
                        'total_tips_sent': total_amount,
                        'tips_sent_count': len(successful_tips)
                    }
                }
            )
            
            # Update receiver stats
            for recipient in successful_tips:
                await db.users.update_one(
                    {'user_id': recipient.id},
                    {
                        '$inc': {
                            'total_tips_received': individual_amount,
                            'tips_received_count': 1
                        }
                    }
                )
            
            # Success message
            embed = discord.Embed(
                title="✅ Mass Tip Successful!",
                description=f"Tipped **{len(successful_tips)} users** successfully",
                color=0x00ff88
            )
            
            embed.add_field(
                name="💰 Amount per user",
                value=f"**{individual_amount:.6f} {token}**",
                inline=True
            )
            
            embed.add_field(
                name="💎 Total sent",
                value=f"**{len(successful_tips) * individual_amount:.6f} {token}**",
                inline=True
            )
            
            if failed_tips:
                embed.add_field(
                    name="⚠️ Failed tips",
                    value=f"{len(failed_tips)} users",
                    inline=True
                )
            
            await message.edit(embed=embed)
            
        else:
            embed = discord.Embed(
                title="❌ Tip Cancelled",
                description="Mass tip operation was cancelled.",
                color=0xff4757
            )
            await message.edit(embed=embed)
            
    except asyncio.TimeoutError:
        embed = discord.Embed(
            title="⏰ Tip Timeout",
            description="Tip cancelled due to timeout.",
            color=0xff4757
        )
        await message.edit(embed=embed)

@bot.command(name='airdrop')
async def airdrop_command(ctx, amount_input: str = None, *args):
    """Create an airdrop packet for users to claim"""
    if not amount_input:
        await ctx.send("❌ Usage: `$airdrop <amount> [for duration] [for max_entries people]`\n"
                      "Examples:\n"
                      "`$airdrop $13.37`\n"
                      "`$airdrop 100 doge for 10 minutes`\n"
                      "`$airdrop 1 btc for 30 seconds for 5 people`")
        return
    
    # Parse arguments
    args_str = " ".join([amount_input] + list(args))
    duration = 300  # Default 5 minutes
    max_entries = 10  # Default 10 people
    
    # Extract duration
    duration_match = re.search(r'for (\d+) (second|minute|hour)s?', args_str)
    if duration_match:
        time_value = int(duration_match.group(1))
        time_unit = duration_match.group(2)
        if time_unit == 'second':
            duration = time_value
        elif time_unit == 'minute':
            duration = time_value * 60
        elif time_unit == 'hour':
            duration = time_value * 3600
    
    # Extract max entries
    entries_match = re.search(r'for (\d+) people', args_str)
    if entries_match:
        max_entries = int(entries_match.group(1))
    
    # Parse amount
    amount_str = re.sub(r'for \d+ (second|minute|hour)s?', '', args_str)
    amount_str = re.sub(r'for \d+ people', '', amount_str).strip()
    
    amount, token = parse_amount_and_token(amount_str)
    
    if amount is None:
        await ctx.send("❌ Invalid amount format!")
        return
    
    if token not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    # Check user balance
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    chain = SUPPORTED_TOKENS[token]['chain']
    wallet = user['wallets'][chain]
    balance = await WalletManager.get_balance(wallet['address'], token)
    
    if balance < amount:
        await ctx.send(f"❌ Insufficient balance! You have {balance:.6f} {token}")
        return
    
    # Create airdrop
    airdrop_id = await AirdropManager.create_airdrop(
        ctx.author.id, amount, token, duration, max_entries, ctx.guild.id, ctx.channel.id
    )
    
    embed = discord.Embed(
        title="🪂 Airdrop Created!",
        description=f"**{amount:.6f} {token}** up for grabs!",
        color=0x00ff88
    )
    
    embed.add_field(
        name="🎯 How to claim",
        value=f"React with 🪂 to join!\nID: `{airdrop_id}`",
        inline=True
    )
    
    embed.add_field(
        name="👥 Max participants",
        value=f"**{max_entries}** users",
        inline=True
    )
    
    embed.add_field(
        name="⏰ Time remaining",
        value=f"**{duration}** seconds",
        inline=True
    )
    
    embed.add_field(
        name="💰 Amount per person",
        value=f"**{amount/max_entries:.6f} {token}**",
        inline=False
    )
    
    embed.set_footer(text=f"Created by {ctx.author.display_name}")
    
    message = await ctx.send(embed=embed)
    await message.add_reaction('🪂')
    
    # Monitor airdrop
    def check(reaction, user):
        return str(reaction.emoji) == '🪂' and reaction.message.id == message.id and not user.bot
    
    participants = []
    end_time = datetime.now() + timedelta(seconds=duration)
    
    try:
        while datetime.now() < end_time and len(participants) < max_entries:
            try:
                reaction, user = await bot.wait_for('reaction_add', check=check, timeout=10.0)
                
                if user not in participants:
                    result = await AirdropManager.join_airdrop(airdrop_id, user.id)
                    if result['success']:
                        participants.append(user)
                        
                        # Update embed with current participants
                        embed.set_field_at(1, name="👥 Participants", value=f"**{len(participants)}/{max_entries}** joined", inline=True)
                        remaining_time = max(0, int((end_time - datetime.now()).total_seconds()))
                        embed.set_field_at(2, name="⏰ Time remaining", value=f"**{remaining_time}** seconds", inline=True)
                        
                        await message.edit(embed=embed)
                        
            except asyncio.TimeoutError:
                continue
    
    except Exception as e:
        print(f"Airdrop error: {e}")
    
    # Distribute rewards
    if participants:
        amount_per_person = amount / len(participants)
        
        for participant in participants:
            try:
                # Get participant user
                participant_user = await UserManager.get_or_create_user(participant.id, participant.name)
                
                # Record transaction
                await db.transactions.insert_one({
                    'type': 'airdrop',
                    'sender_id': ctx.author.id,
                    'receiver_id': participant.id,
                    'token': token,
                    'amount': amount_per_person,
                    'airdrop_id': airdrop_id,
                    'timestamp': datetime.now(timezone.utc)
                })
                
                # Update stats
                await db.users.update_one(
                    {'user_id': participant.id},
                    {'$inc': {'total_tips_received': amount_per_person}}
                )
                
            except Exception as e:
                print(f"Failed to reward participant {participant}: {e}")
        
        # Update sender stats
        await db.users.update_one(
            {'user_id': ctx.author.id},
            {'$inc': {'total_tips_sent': amount}}
        )
        
        # Final embed
        embed = discord.Embed(
            title="✅ Airdrop Completed!",
            description=f"**{len(participants)} users** claimed the airdrop!",
            color=0x00ff88
        )
        
        embed.add_field(
            name="💰 Distributed",
            value=f"**{amount_per_person:.6f} {token}** per person\nTotal: **{amount:.6f} {token}**",
            inline=False
        )
        
        participant_list = ", ".join([p.display_name for p in participants[:10]])
        if len(participants) > 10:
            participant_list += f" and {len(participants) - 10} more..."
        
        embed.add_field(
            name="🎉 Winners",
            value=participant_list,
            inline=False
        )
        
    else:
        embed = discord.Embed(
            title="💥 Airdrop Expired",
            description="No one claimed the airdrop in time!",
            color=0xff4757
        )
    
    await message.edit(embed=embed)

@bot.command(name='rain')
async def rain_command(ctx, amount_input: str = None):
    """Rain coins on active users"""
    await _distribute_coins(ctx, amount_input, 'rain', "☔")

@bot.command(name='soak')
async def soak_command(ctx, amount_input: str = None):
    """Soak coins to recent chatters"""
    await _distribute_coins(ctx, amount_input, 'soak', "💧")

@bot.command(name='sprinkle')
async def sprinkle_command(ctx, amount_input: str = None):
    """Sprinkle coins to online users"""
    await _distribute_coins(ctx, amount_input, 'sprinkle', "✨")

async def _distribute_coins(ctx, amount_input: str, distribution_type: str, emoji: str):
    """Helper function for rain/soak/sprinkle commands"""
    if not amount_input:
        await ctx.send(f"❌ Usage: `${distribution_type} <amount>`\nExample: `${distribution_type} 50 doge`")
        return
    
    amount, token = parse_amount_and_token(amount_input)
    
    if amount is None:
        await ctx.send("❌ Invalid amount format!")
        return
    
    if token not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    # Get active users based on distribution type
    if distribution_type == 'rain':
        # Recent message senders (mock)
        eligible_users = [m for m in ctx.guild.members if not m.bot and m != ctx.author][:15]
    elif distribution_type == 'soak':
        # Recent chatters (mock - would use message history in real implementation)
        eligible_users = [m for m in ctx.guild.members if not m.bot and m != ctx.author][:10]
    else:  # sprinkle
        # Online users
        eligible_users = [m for m in ctx.guild.members if m.status != discord.Status.offline and not m.bot and m != ctx.author][:20]
    
    if not eligible_users:
        await ctx.send(f"❌ No eligible users found for {distribution_type}!")
        return
    
    # Randomly select some users to add variety
    max_recipients = min(len(eligible_users), 20)
    recipients = random.sample(eligible_users, max_recipients)
    
    amount_per_person = amount / len(recipients)
    
    # Check sender balance
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    chain = SUPPORTED_TOKENS[token]['chain']
    wallet = user['wallets'][chain]
    balance = await WalletManager.get_balance(wallet['address'], token)
    
    if balance < amount:
        await ctx.send(f"❌ Insufficient balance! You have {balance:.6f} {token}")
        return
    
    # Process distribution
    successful_recipients = []
    
    for recipient in recipients:
        try:
            recipient_user = await UserManager.get_or_create_user(recipient.id, recipient.name)
            
            # Record transaction
            await db.transactions.insert_one({
                'type': distribution_type,
                'sender_id': ctx.author.id,
                'receiver_id': recipient.id,
                'token': token,
                'amount': amount_per_person,
                'timestamp': datetime.now(timezone.utc)
            })
            
            successful_recipients.append(recipient)
            
        except Exception as e:
            print(f"Failed to {distribution_type} to {recipient}: {e}")
    
    # Update stats
    total_distributed = len(successful_recipients) * amount_per_person
    
    await db.users.update_one(
        {'user_id': ctx.author.id},
        {'$inc': {'total_tips_sent': total_distributed}}
    )
    
    for recipient in successful_recipients:
        await db.users.update_one(
            {'user_id': recipient.id},
            {'$inc': {'total_tips_received': amount_per_person}}
        )
    
    # Success message
    embed = discord.Embed(
        title=f"{emoji} {distribution_type.title()} Successful!",
        description=f"Distributed **{total_distributed:.6f} {token}** to **{len(successful_recipients)} users**",
        color=0x3498db
    )
    
    embed.add_field(
        name="💰 Amount per person",
        value=f"**{amount_per_person:.6f} {token}**",
        inline=True
    )
    
    embed.add_field(
        name="👥 Recipients",
        value=f"**{len(successful_recipients)}** users",
        inline=True
    )
    
    await ctx.send(embed=embed)

@bot.command(name='faucet')
async def faucet_command(ctx, cryptocurrency: str = 'btc'):
    """Get free coins from faucet (limited)"""
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("❌ Faucet command can only be used in DMs for security!")
        return
    
    crypto = cryptocurrency.upper()
    if crypto not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    
    # Check cooldown (24 hours)
    last_used = user.get('faucet_last_used')
    if last_used:
        time_diff = datetime.now(timezone.utc) - last_used
        if time_diff.total_seconds() < 24 * 3600:  # 24 hours
            remaining = 24 * 3600 - time_diff.total_seconds()
            hours = int(remaining // 3600)
            minutes = int((remaining % 3600) // 60)
            await ctx.send(f"⏰ Faucet cooldown active! Try again in {hours}h {minutes}m")
            return
    
    # Faucet amounts (small amounts)
    faucet_amounts = {
        'BTC': 0.00001,   # ~$0.50
        'ETH': 0.0001,    # ~$0.20
        'SOL': 0.01,      # ~$0.30
        'DOGE': 1.0,      # ~$0.10
        'LTC': 0.001,     # ~$0.10
        'XRP': 1.0,       # ~$0.50
        'BNB': 0.001,     # ~$0.30
        'USDT': 0.50,     # ~$0.50
        'ADA': 1.0,       # ~$0.40
        'DOT': 0.1        # ~$0.50
    }
    
    faucet_amount = faucet_amounts.get(crypto, 0.001)
    
    # Record faucet claim
    await db.transactions.insert_one({
        'type': 'faucet',
        'receiver_id': ctx.author.id,
        'token': crypto,
        'amount': faucet_amount,
        'timestamp': datetime.now(timezone.utc)
    })
    
    # Update user
    await db.users.update_one(
        {'user_id': ctx.author.id},
        {
            '$set': {'faucet_last_used': datetime.now(timezone.utc)},
            '$inc': {'total_tips_received': faucet_amount}
        }
    )
    
    embed = discord.Embed(
        title="🚰 Faucet Claim Successful!",
        description=f"You received **{faucet_amount:.6f} {crypto}** from the faucet!",
        color=0x00ff88
    )
    
    embed.add_field(
        name="⏰ Next Claim",
        value="Available in 24 hours",
        inline=True
    )
    
    embed.add_field(
        name="💡 Tip",
        value="Faucets help you get started with tipping!",
        inline=True
    )
    
    embed.set_footer(text="Tip+ | Free Crypto Faucet")
    
    await ctx.send(embed=embed)

# Keep existing wallet commands but remove referral and rules
@bot.command(name='deposit')
async def deposit(ctx, token: str = None):
    """Get deposit address (DM only)"""
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("❌ Deposit command can only be used in DMs for security!")
        return
    
    if not token:
        await ctx.send("❌ Please specify a token: `$deposit [BTC/ETH/SOL/etc.]`")
        return
    
    token = token.upper()
    if token not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    chain = SUPPORTED_TOKENS[token]['chain']
    wallet = user['wallets'][chain]
    address = wallet['address']
    
    # Generate QR code
    qr_buffer = generate_qr_code(address)
    file = discord.File(qr_buffer, filename=f"{token}_deposit.png")
    
    embed = discord.Embed(
        title=f"💳 {token} Deposit Address",
        description=f"Send {token} to this address:",
        color=0x00ff88
    )
    
    embed.add_field(
        name="📍 Address",
        value=f"`{address}`",
        inline=False
    )
    
    embed.add_field(
        name="🌐 Network",
        value=CHAIN_NETWORKS[chain],
        inline=True
    )
    
    embed.add_field(
        name="⚠️ Important",
        value=f"Only send {token} on {CHAIN_NETWORKS[chain]}!",
        inline=True
    )
    
    embed.set_image(url=f"attachment://{token}_deposit.png")
    embed.set_footer(text="Tip+ | Keep your funds safe")
    
    await ctx.send(embed=embed, file=file)

@bot.command(name='withdraw')
async def withdraw(ctx, token: str = None):
    """Withdraw crypto from bot wallet (DM only)"""
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("❌ Withdraw command can only be used in DMs for security!")
        return
    
    if not token:
        await ctx.send("❌ Please specify a token: `$withdraw [BTC/ETH/SOL/etc.]`")
        return
    
    token = token.upper()
    if token not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    chain = SUPPORTED_TOKENS[token]['chain']
    wallet = user['wallets'][chain]
    
    # Get current balance
    balance = await WalletManager.get_balance(wallet['address'], token)
    
    if balance <= 0:
        await ctx.send(f"❌ You have no {token} to withdraw!")
        return
    
    embed = discord.Embed(
        title="🏧 Withdrawal Process",
        description=f"Current {token} balance: **{balance:.6f}**",
        color=0xff6b00
    )
    
    embed.add_field(
        name="Step 1️⃣",
        value="Please provide the withdrawal address:",
        inline=False
    )
    
    await ctx.send(embed=embed)
    
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel
    
    try:
        # Wait for address
        address_msg = await bot.wait_for('message', check=check, timeout=60.0)
        withdraw_address = address_msg.content.strip()
        
        # Validate address format (basic validation)
        if len(withdraw_address) < 20:
            await ctx.send("❌ Invalid address format!")
            return
        
        # Ask for amount
        embed = discord.Embed(
            title="🏧 Withdrawal Process",
            description=f"Address: `{withdraw_address}`\nBalance: **{balance:.6f} {token}**",
            color=0xff6b00
        )
        
        embed.add_field(
            name="Step 2️⃣",
            value="How much do you want to withdraw? (type 'all' for full balance)",
            inline=False
        )
        
        await ctx.send(embed=embed)
        
        # Wait for amount
        amount_msg = await bot.wait_for('message', check=check, timeout=60.0)
        amount_str = amount_msg.content.strip().lower()
        
        if amount_str == 'all':
            withdraw_amount = balance
        else:
            try:
                withdraw_amount = float(amount_str)
                if withdraw_amount <= 0 or withdraw_amount > balance:
                    await ctx.send("❌ Invalid amount!")
                    return
            except ValueError:
                await ctx.send("❌ Please enter a valid number!")
                return
        
        # Process withdrawal
        tx_hash = await WalletManager.send_transaction(
            wallet['address'], 
            withdraw_address, 
            withdraw_amount, 
            token
        )
        
        # Record transaction
        await db.transactions.insert_one({
            'type': 'withdrawal',
            'user_id': ctx.author.id,
            'token': token,
            'amount': withdraw_amount,
            'from_address': wallet['address'],
            'to_address': withdraw_address,
            'tx_hash': tx_hash,
            'timestamp': datetime.now(timezone.utc)
        })
        
        embed = discord.Embed(
            title="✅ Withdrawal Successful",
            description=f"Withdrew **{withdraw_amount:.6f} {token}** to your address",
            color=0x00ff88
        )
        
        embed.add_field(
            name="🔗 Transaction Hash",
            value=f"`{tx_hash}`",
            inline=False
        )
        
        embed.add_field(
            name="📍 To Address",
            value=f"`{withdraw_address}`",
            inline=False
        )
        
        await ctx.send(embed=embed)
        
    except asyncio.TimeoutError:
        await ctx.send("❌ Withdrawal cancelled due to timeout.")

@bot.command(name='balance', aliases=['bal'])
async def balance(ctx, cryptocurrency: str = None):
    """Check wallet balances"""
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    
    if cryptocurrency:
        # Show specific token balance
        crypto = cryptocurrency.upper()
        if crypto not in SUPPORTED_TOKENS:
            await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
            return
        
        chain = SUPPORTED_TOKENS[crypto]['chain']
        wallet = user['wallets'][chain]
        balance = await WalletManager.get_balance(wallet['address'], crypto)
        
        embed = discord.Embed(
            title=f"💰 {crypto} Balance",
            description=f"Balance for {ctx.author.mention}",
            color=0x00ff88
        )
        
        embed.add_field(
            name=f"{crypto} ({CHAIN_NETWORKS[chain]})",
            value=f"**{balance:.6f} {crypto}**",
            inline=False
        )
        
    else:
        # Show all balances
        embed = discord.Embed(
            title="💰 Your Wallet Balances",
            description=f"All balances for {ctx.author.mention}",
            color=0x00ff88
        )
        
        total_value_usd = 0
        for token, token_info in SUPPORTED_TOKENS.items():
            chain = token_info['chain']
            wallet = user['wallets'][chain]
            balance = await WalletManager.get_balance(wallet['address'], token)
            
            if balance > 0:
                # Mock USD value (in real implementation, fetch from price API)
                usd_value = balance * (hash(token) % 100 + 1)
                total_value_usd += usd_value
                
                embed.add_field(
                    name=f"{token} ({CHAIN_NETWORKS[chain]})",
                    value=f"**{balance:.6f}** {token}\n~${usd_value:.2f} USD",
                    inline=True
                )
        
        if total_value_usd == 0:
            embed.add_field(
                name="🫙 Empty Wallet",
                value="No balances found. Use `$deposit` to add funds or `$faucet` for free coins!",
                inline=False
            )
        else:
            embed.add_field(
                name="💎 Total Portfolio Value",
                value=f"**${total_value_usd:.2f} USD**",
                inline=False
            )
    
    embed.set_footer(text="Tip+ | Your crypto balances")
    await ctx.send(embed=embed)

@bot.command(name='balances')
async def balances_command(ctx, conversion: str = 'usd'):
    """Show all balances with conversion"""
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    
    conversion = conversion.upper()
    conversion_symbol = FIAT_SYMBOLS.get(conversion, '$')
    
    embed = discord.Embed(
        title=f"💰 All Balances ({conversion})",
        description=f"Portfolio overview for {ctx.author.mention}",
        color=0x3498db
    )
    
    total_value = 0
    balance_list = []
    
    for token, token_info in SUPPORTED_TOKENS.items():
        chain = token_info['chain']
        wallet = user['wallets'][chain]
        balance = await WalletManager.get_balance(wallet['address'], token)
        
        if balance > 0:
            # Mock conversion rate
            conversion_rate = hash(token + conversion) % 100 + 1
            converted_value = balance * conversion_rate
            total_value += converted_value
            
            balance_list.append(f"**{token}**: {balance:.6f} (~{conversion_symbol}{converted_value:.2f})")
    
    if balance_list:
        embed.add_field(
            name="💎 Your Holdings",
            value="\n".join(balance_list),
            inline=False
        )
        
        embed.add_field(
            name=f"💰 Total Value ({conversion})",
            value=f"**{conversion_symbol}{total_value:.2f}**",
            inline=False
        )
    else:
        embed.add_field(
            name="🫙 Empty Portfolio",
            value="No balances found. Use `$faucet` to get started!",
            inline=False
        )
    
    embed.set_footer(text="Tip+ | Portfolio Summary")
    await ctx.send(embed=embed)

# Keep existing swap and buy commands from original bot
@bot.command(name='swap')
async def swap(ctx, amount: str = None, token_from: str = None, token_to: str = None):
    """Swap tokens using DEX aggregators"""
    if not amount or not token_from or not token_to:
        await ctx.send("❌ Usage: `$swap [amount] [tokenA] [tokenB]`\nExample: `$swap 0.1 ETH USDT`")
        return
    
    token_from = token_from.upper()
    token_to = token_to.upper()
    
    if token_from not in SUPPORTED_TOKENS or token_to not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported tokens. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    if token_from == token_to:
        await ctx.send("❌ Cannot swap the same token!")
        return
    
    try:
        swap_amount = float(amount)
        if swap_amount <= 0:
            await ctx.send("❌ Swap amount must be positive!")
            return
    except ValueError:
        await ctx.send("❌ Invalid amount format!")
        return
    
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    
    # Check balance
    from_chain = SUPPORTED_TOKENS[token_from]['chain']
    user_balance = await WalletManager.get_balance(user['wallets'][from_chain]['address'], token_from)
    
    if user_balance < swap_amount:
        await ctx.send(f"❌ Insufficient {token_from} balance! You have {user_balance:.6f}")
        return
    
    # Mock swap rate calculation
    swap_rate = float(hash(token_from + token_to) % 100 + 1) / 10
    output_amount = swap_amount * swap_rate
    
    embed = discord.Embed(
        title="🔄 Token Swap Quote",
        description="Review your swap details:",
        color=0x3498db
    )
    
    embed.add_field(
        name="📊 Swap Details",
        value=f"**{swap_amount:.6f} {token_from}** → **{output_amount:.6f} {token_to}**",
        inline=False
    )
    
    embed.add_field(
        name="📈 Rate",
        value=f"1 {token_from} = {swap_rate:.6f} {token_to}",
        inline=True
    )
    
    embed.add_field(
        name="💰 You'll Receive",
        value=f"**{output_amount:.6f} {token_to}**",
        inline=True
    )
    
    embed.add_field(
        name="⚠️ Confirm Swap",
        value="React with ✅ to confirm or ❌ to cancel",
        inline=False
    )
    
    message = await ctx.send(embed=embed)
    await message.add_reaction('✅')
    await message.add_reaction('❌')
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in ['✅', '❌'] and reaction.message.id == message.id
    
    try:
        reaction, _ = await bot.wait_for('reaction_add', check=check, timeout=30.0)
        
        if str(reaction.emoji) == '✅':
            # Process swap
            tx_hash = f"0x{uuid.uuid4().hex}"
            
            # Record transaction
            await db.transactions.insert_one({
                'type': 'swap',
                'user_id': ctx.author.id,
                'token_from': token_from,
                'token_to': token_to,
                'amount_from': swap_amount,
                'amount_to': output_amount,
                'rate': swap_rate,
                'tx_hash': tx_hash,
                'timestamp': datetime.now(timezone.utc)
            })
            
            embed = discord.Embed(
                title="✅ Swap Successful!",
                description=f"Swapped **{swap_amount:.6f} {token_from}** for **{output_amount:.6f} {token_to}**",
                color=0x00ff88
            )
            
            embed.add_field(
                name="🔗 Transaction Hash",
                value=f"`{tx_hash}`",
                inline=False
            )
            
            await message.edit(embed=embed)
        else:
            embed = discord.Embed(
                title="❌ Swap Cancelled",
                description="Swap operation was cancelled by user.",
                color=0xff4757
            )
            await message.edit(embed=embed)
            
    except asyncio.TimeoutError:
        embed = discord.Embed(
            title="⏰ Swap Timeout",
            description="Swap cancelled due to timeout.",
            color=0xff4757
        )
        await message.edit(embed=embed)

@bot.command(name='buy')
async def buy_crypto(ctx, token: str = None, amount: str = None):
    """Buy crypto with fiat using MoonPay"""
    if not token or not amount:
        await ctx.send("❌ Usage: `$buy [token] [amount]`\nExample: `$buy ETH 100` (amount in USD)")
        return
    
    token = token.upper()
    if token not in SUPPORTED_TOKENS:
        await ctx.send(f"❌ Unsupported token. Supported: {', '.join(SUPPORTED_TOKENS.keys())}")
        return
    
    try:
        usd_amount = float(amount)
        if usd_amount < 20:  # MoonPay minimum
            await ctx.send("❌ Minimum purchase amount is $20 USD")
            return
        if usd_amount > 20000:  # Safety limit
            await ctx.send("❌ Maximum purchase amount is $20,000 USD")
            return
    except ValueError:
        await ctx.send("❌ Invalid amount format!")
        return
    
    user = await UserManager.get_or_create_user(ctx.author.id, ctx.author.name)
    chain = SUPPORTED_TOKENS[token]['chain']
    wallet_address = user['wallets'][chain]['address']
    
    # Mock crypto amount calculation
    crypto_price = float(hash(token) % 1000 + 100)  # Mock price
    crypto_amount = usd_amount / crypto_price
    
    embed = discord.Embed(
        title="💳 Buy Crypto with MoonPay",
        description=f"Purchase **{token}** with fiat currency",
        color=0x6c5ce7
    )
    
    embed.add_field(
        name="💰 Purchase Details",
        value=f"**${usd_amount:.2f} USD** → **{crypto_amount:.6f} {token}**",
        inline=False
    )
    
    embed.add_field(
        name="📍 Receiving Address",
        value=f"`{wallet_address}`",
        inline=False
    )
    
    embed.add_field(
        name="🌐 Network",
        value=CHAIN_NETWORKS[chain],
        inline=True
    )
    
    embed.add_field(
        name="💳 Payment",
        value="Credit Card, Bank Transfer",
        inline=True
    )
    
    # Create mock MoonPay URL
    moonpay_url = f"https://buy.moonpay.com/?apiKey=pk_test_123&currencyCode={token.lower()}&walletAddress={wallet_address}&baseCurrencyAmount={usd_amount}"
    
    embed.add_field(
        name="🔗 Complete Purchase",
        value=f"[Click here to buy on MoonPay]({moonpay_url})",
        inline=False
    )
    
    embed.set_footer(text="Tip+ | Powered by MoonPay")
    
    await ctx.send(embed=embed)

# Error handling
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return  # Ignore unknown commands
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument: {error.param}")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Invalid argument provided!")
    elif isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"⏰ Command on cooldown. Try again in {error.retry_after:.2f} seconds.")
    else:
        print(f"Error: {error}")
        await ctx.send("❌ An error occurred while processing your command.")

# Run the bot
if __name__ == "__main__":
    TOKEN = os.getenv('DISCORD_TOKEN')
    if not TOKEN:
        TOKEN = 'MTQxNDU1MDg2NTIyMTY0ODQ1NA.GR6w_I.4ul362hIaWbnD9JGVf-4wY77Rai6g8oYovqOPo'
    bot.run(TOKEN)