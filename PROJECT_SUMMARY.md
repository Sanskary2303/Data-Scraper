# Project Structure and Usage Summary

## 📁 File Overview

```
DataCollector/
├── 📄 speaker_collector.py      # Main script - run this to collect speakers
├── 📄 cli.py                    # Command-line interface with advanced options
├── 📄 github_collector.py       # GitHub API integration for finding contributors
├── 📄 conference_scraper.py     # Web scraper for conference speaker pages
├── 📄 config.py                 # Configuration settings
├── 📄 utils.py                  # Utility functions for data validation
├── 📄 setup.py                  # Setup and installation script
├── 📄 test_setup.py            # Test script to verify installation
├── 📄 requirements.txt          # Python package dependencies
├── 📄 .env                      # Environment variables (add your GitHub token here)
├── 📄 .env.example             # Environment variables template
├── 📄 config_custom_example.py # Advanced configuration example
└── 📄 README.md                # Comprehensive documentation
```

## 🚀 Quick Start

1. **Basic Collection** (easiest):
   ```bash
   python speaker_collector.py
   ```

2. **With GitHub Token** (recommended for better results):
   - Edit `.env` file and add your GitHub token
   - Get token from: https://github.com/settings/tokens
   - Then run: `python speaker_collector.py`

3. **Command Line Options**:
   ```bash
   python cli.py collect                    # Full collection
   python cli.py collect --github-only      # GitHub only
   python cli.py collect --conferences-only # Conferences only
   python cli.py validate speakers_database.csv # Validate results
   ```

## 📊 What You'll Get

**Output File**: `speakers_database.csv` with columns:
- Full Name
- Project/Contribution 
- GitHub Profile
- Email Address
- Affiliation/Organization
- Source Link
- Date Collected

**Expected Results** (without GitHub token):
- 50-200 speakers from conference sites
- Limited GitHub data due to rate limiting

**Expected Results** (with GitHub token):
- 500-2000+ speakers
- Rich GitHub contributor data
- Email addresses from commit history

## 🔧 Data Sources

### GitHub API Sources:
- Top contributors from popular open-source repositories
- Repositories tagged with: open-source, linux, foss, python, etc.
- User profiles and public email addresses
- Commit history for email discovery

### Conference Sources:
- FOSDEM speaker pages
- PyCon conference speakers  
- Linux conferences
- Open Source Summit
- Other configurable conference sites

## ⚙️ Customization

**Basic Settings** (`config.py`):
- GitHub topics to search
- Conference URLs
- Minimum repository stars
- Output file settings

**Advanced Settings** (`config_custom_example.py`):
- Additional GitHub topics
- Specific organizations to target
- Custom conference URLs
- Domain focus areas

## 🛠️ Utilities

```bash
# Validate email addresses in results
python utils.py validate_emails speakers_database.csv

# Check GitHub profile accessibility
python utils.py check_github speakers_database.csv

# Generate detailed statistics
python utils.py stats speakers_database.csv

# Extract just email addresses
python utils.py emails speakers_database.csv
```

## 🔍 Troubleshooting

**Common Issues**:

1. **Rate Limited**: Add GitHub token to `.env` file
2. **No Results**: Check internet connection and configuration
3. **Missing Dependencies**: Run `pip install -r requirements.txt`
4. **Test Failures**: Run `python test_setup.py` to diagnose

**Performance Tips**:
- Use GitHub token for 5000 requests/hour vs 60/hour
- Customize `config.py` to focus on specific topics
- Use `--github-only` for faster collection
- Run during off-peak hours for better web scraping

## 📈 Expected Performance

**Without GitHub Token**:
- ~5-10 minutes for conference scraping
- Limited GitHub data (60 API calls/hour)
- 50-200 total speakers

**With GitHub Token**:
- ~30-60 minutes for full collection  
- Rich GitHub data (5000 API calls/hour)
- 500-2000+ total speakers
- Email discovery from commit history

## 🔒 Privacy & Ethics

This tool only collects **publicly available** information:
- Public GitHub profiles
- Public conference speaker listings  
- Public email addresses in commits/profiles

**Please use responsibly**:
- Respect rate limits and terms of service
- Don't use for spam or unwanted contact
- Consider data protection laws in your jurisdiction
- Obtain consent before contacting speakers

## 🎯 Next Steps

1. **Run the collector**: `python speaker_collector.py`
2. **Review results**: Open `speakers_database.csv`
3. **Validate data**: `python cli.py validate speakers_database.csv`
4. **Customize**: Edit `config.py` for your specific needs
5. **Enhance**: Add GitHub token for better results

## 💡 Pro Tips

- **Start small**: Test with a few topics first
- **Monitor progress**: Watch terminal output for real-time feedback
- **Regular updates**: Re-run periodically as new speakers emerge
- **Data quality**: Use validation tools to ensure clean data
- **Backup results**: Keep copies of successful collections

---

**Ready to build your speaker database? Run:**
```bash
python speaker_collector.py
```
