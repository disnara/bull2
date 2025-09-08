# Tip+ Discord Bot - Enhanced Edition 🚀

The ultimate crypto-native Discord tipping bot with advanced features and comprehensive command set!

## 🆕 Recent Improvements

### ✅ **Removed Commands**
- ❌ `$rules` - Removed as requested
- ❌ `$referral` - Removed as requested

### 🆕 **New Utility Commands**
- ⚒️ `$convert <amount>` - Shows exchange rates for entered amount
- ⚒️ `$ticker [cryptocurrency]` - Displays coin price and market cap from CoinGecko
- ⚒️ `$mining [cryptocurrency]` - Shows hashrate and difficulty for selected currency
- ⚒️ `$pools [cryptocurrency]` - Lists top mining pools by hashrate
- ⚒️ `$uniswap [token]` - Shows Uniswap data about selected Ethereum token
- ⚒️ `$top [cryptocurrency]` - Server leaderboard of top tippers by USD total or by selected currency
- ⚒️ `$tip stats [cryptocurrency]` - See how many coins you've sent or received

### 💰 **Enhanced Wallet Commands**
- 🔥 **Enhanced `$tip`** - Now supports groups, modifiers, and fiat conversion!
  - `$tip @user $5` - Tip with fiat amount
  - `$tip @role 100 doge each` - Tip each member of a role
  - `$tip online @Members a coffee` - Tip online members with fun amounts
  - `$tip 5 random @Role 0.1 btc each` - Tip random selection of users
  
- 🪂 `$airdrop <amount> [for duration] [for max entries]` - Leave packets for anyone to pick up
- ☔ `$rain <amount>` - Rain coins on active users  
- 💧 `$soak <amount>` - Soak coins to recent chatters
- ✨ `$sprinkle <amount>` - Sprinkle coins to online users
- 🚰 `$faucet [cryptocurrency]` - Get free coins (24-hour cooldown)
- 💰 `$balances [conversion]` - Display all balances with optional conversion

### 🎮 **Interactive Help System**
- 🤖 Interactive button-based help system
- 📋 Categorized commands (Utilities, Wallet, Trading, Info)
- 💡 Detailed examples and usage instructions

### 🪙 **Expanded Token Support**
- **New tokens added**: DOGE, LTC, ADA, DOT
- **Total supported**: BTC, ETH, SOL, BNB, USDT, XRP, DOGE, LTC, ADA, DOT
- **Multi-chain support**: 9 different blockchain networks

### 💱 **Advanced Fiat & Fun Currency Support**
- **Fiat currencies**: USD ($), EUR (€), GBP (£), JPY (¥), CAD, AUD, CHF, CNY
- **Fun currencies**: ☕ coffee, 🍺 beer, 🌮 taco, 🍩 donut
- **Smart conversion**: Automatic fiat-to-crypto conversion in tip commands

## 📋 Command Categories

### ⚒️ Utilities
| Command | Description | Example |
|---------|-------------|---------|
| `convert <amount>` | Exchange rate conversion | `$convert $10`, `$convert 500 doge` |
| `ticker [crypto]` | Coin price & market cap | `$ticker btc`, `$ticker eth` |
| `mining [crypto]` | Mining stats & difficulty | `$mining doge`, `$mining btc` |
| `pools [crypto]` | Top mining pools | `$pools ltc`, `$pools eth` |
| `uniswap [token]` | Uniswap DEX data | `$uniswap link`, `$uniswap uni` |
| `top [crypto]` | Server tipping leaderboard | `$top`, `$top eth` |
| `tip stats [crypto]` | Personal tip statistics | `$tip stats`, `$tip stats doge` |

### 💰 Wallet Commands
| Command | Description | Example |
|---------|-------------|---------|
| `tip <recipients> <amount>` | Enhanced tipping system | `$tip @user $5`, `$tip @role 100 doge each` |
| `airdrop <amount> [options]` | Create claimable packets | `$airdrop $13.37`, `$airdrop 100 doge for 10 minutes` |
| `rain/soak/sprinkle <amount>` | Distribute to active users | `$rain 50 doge`, `$soak $10` |
| `balance [crypto]` | Check balances | `$balance`, `$balance doge` |
| `balances [conversion]` | All balances with conversion | `$balances`, `$balances eur` |
| `deposit [crypto]` | Get deposit address + QR | `$deposit`, `$deposit ethereum` |
| `withdraw [crypto]` | Withdraw to external wallet | `$withdraw btc` (DM only) |
| `faucet [crypto]` | Get free coins (24h cooldown) | `$faucet`, `$faucet doge` |

### 🔄 Trading Commands
| Command | Description | Example |
|---------|-------------|---------|
| `swap <amount> <from> <to>` | Token swapping | `$swap 0.1 ETH USDT` |
| `buy <token> <amount>` | Buy crypto with fiat | `$buy ETH 100` |

## 🌟 Key Features

### 🎯 **Smart Tipping System**
- **Group tipping**: Tip roles, online users, random selections
- **Fiat support**: Use `$5`, `€10`, `£20` directly in tips
- **Fun amounts**: Tip with `coffee`, `beer`, `taco`, `donut`
- **Mass distribution**: Rain, soak, and sprinkle commands
- **Confirmation system**: Review before sending large tips

### 🪂 **Airdrop System**
- **Interactive claiming**: React to join airdrops
- **Flexible timing**: Set custom durations (seconds, minutes, hours)
- **Participant limits**: Control max number of claimers
- **Real-time updates**: Live participant count and countdown

### 📊 **Market Data Integration**
- **Live prices**: Real-time data from CoinGecko API
- **Mining statistics**: Network hashrate and difficulty
- **DEX data**: Uniswap trading information
- **Conversion tools**: Multi-currency support

### 🔒 **Enhanced Security**
- **DM-only sensitive commands**: Deposits, withdrawals, faucet
- **Transaction confirmation**: Review before executing
- **Rate limiting**: Faucet cooldowns and anti-spam
- **Input validation**: Comprehensive amount and address checking

### 🎮 **User Experience**
- **Interactive help**: Button-based navigation
- **Rich embeds**: Beautiful, informative displays
- **Progress tracking**: Real-time updates during operations
- **Error handling**: Clear, helpful error messages

## 🚀 Installation & Setup

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your Discord token
   ```

3. **Start MongoDB**
   ```bash
   mongod --dbpath /data/db
   ```

4. **Run Bot**
   ```bash
   python bot.py
   ```

5. **Test Components**
   ```bash
   python test_bot.py
   python test_commands.py
   ```

## 🌐 Supported Networks & Tokens

| Token | Network | Decimals | CoinGecko ID |
|-------|---------|----------|--------------|
| BTC | Bitcoin Network | 8 | bitcoin |
| ETH | Ethereum Mainnet | 18 | ethereum |
| SOL | Solana Mainnet | 9 | solana |
| BNB | Binance Smart Chain | 18 | binancecoin |
| USDT | Ethereum Mainnet | 6 | tether |
| XRP | XRP Ledger | 6 | ripple |
| DOGE | Dogecoin Network | 8 | dogecoin |
| LTC | Litecoin Network | 8 | litecoin |
| ADA | Cardano Network | 6 | cardano |
| DOT | Polkadot Network | 10 | polkadot |

## 💡 Usage Examples

### Enhanced Tipping
```bash
# Basic tips
$tip @alice $5
$tip @bob 0.1 btc

# Group tipping
$tip @Developers 100 doge each
$tip online @Members a coffee
$tip 5 random @Community 0.01 eth each

# Fun currency tips
$tip @friend a beer
$tip @helper 2 tacos
```

### Airdrops & Distribution
```bash
# Create airdrops
$airdrop $50
$airdrop 100 doge for 10 minutes
$airdrop 1 btc for 30 seconds for 5 people

# Mass distribution
$rain 50 doge
$soak $20
$sprinkle 0.01 btc
```

### Market Data
```bash
# Price checking
$ticker btc
$convert $100
$convert 1000 doge

# Mining information
$mining btc
$pools eth

# DEX data
$uniswap link
```

## 🛡️ Security Features

- **Private key encryption** (when implemented with real wallets)
- **DM-only sensitive operations**
- **Transaction confirmation dialogs**
- **Rate limiting and cooldowns**
- **Input validation and sanitization**
- **Secure wallet address generation**

## 🔧 Technical Stack

- **Discord.py 2.3.2** - Discord bot framework
- **MongoDB + Motor** - Async database operations
- **aiohttp** - HTTP client for API calls
- **QRCode + Pillow** - QR code generation
- **python-dotenv** - Environment management

## 📈 Performance Features

- **Async operations** - Non-blocking command execution
- **Database indexing** - Fast user and transaction lookups
- **API caching** - Reduced external API calls
- **Batch operations** - Efficient mass tipping
- **Memory optimization** - Efficient data structures

## 🆘 Support & Contributing

For support, feature requests, or bug reports:
- **Discord**: Join our support server
- **GitHub**: Create an issue or pull request
- **Email**: support@tipplus.bot

## 📄 License

MIT License - see LICENSE file for details.

---

**🎉 Ready to revolutionize Discord tipping!** 

The enhanced Tip+ bot now offers the most comprehensive cryptocurrency tipping experience on Discord, with advanced features that go far beyond basic tipping functionality.