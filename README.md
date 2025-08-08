# Open Source Conference Speaker Database Collector

This tool automates the process of building a database of potential speakers for Open Source Conferences by extracting publicly available information from multiple sources.

## Features

- **GitHub API Integration**: Find top contributors and maintainers from repositories with open-source, linux, FOSS, and other relevant tags
- **Conference Web Scraping**: Extract speaker information from FOSDEM, PyCon, OSCON, and other conference websites
- **Email Discovery**: Attempt to find publicly available email addresses from GitHub commits and profiles
- **Data Enhancement**: Enrich collected data with additional information from multiple sources
- **Duplicate Detection**: Intelligent deduplication based on names and GitHub profiles
- **Export Functionality**: Generate CSV files ready for import into spreadsheets or databases
- **Validation Tools**: Verify email addresses and GitHub profile accessibility

## Installation

1. Clone or download this repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the setup script:
```bash
python setup.py
```

4. Create a `.env` file and add your GitHub token (optional but recommended):
```bash
cp .env.example .env
# Edit .env and add your GitHub token
```

## GitHub Token Setup

For best results, create a GitHub personal access token:

1. Go to https://github.com/settings/tokens
2. Create a new token with `public_repo`, `read:user`, and `user:email` scopes
3. Add it to your `.env` file as `GITHUB_TOKEN=your_token_here`

Without a token, you'll be limited to 60 API requests per hour instead of 5,000.

## Usage

### Quick Start
```bash
python speaker_collector.py
```

### Conference Discovery
The tool can automatically discover current and upcoming tech conferences from various listing sites:

```bash
# Discover conferences and scrape speakers
python cli.py discover

# Only discover conferences (no speaker scraping)
python cli.py discover --conferences-only

# Custom output files
python cli.py discover --output my_discovered_speakers.csv --conferences-output my_conferences.json
```

**Conference Sources:**
- Eventbrite (tech events)
- Meetup (technology meetups)
- Conferences.IO
- PaperCall.io (call for papers)
- Sessionize
- DevEvents
- TechConferences.org

The discovery feature will:
1. Scan multiple conference listing websites
2. Identify tech-related conferences using keyword filtering
3. Extract conference details (name, URL, date, source)
4. Optionally scrape speaker information from discovered conferences
5. Save results to CSV and JSON files

### Command Line Interface
```bash
# Collect from all sources
python cli.py collect

# Collect only from GitHub
python cli.py collect --github-only

# Collect only from conferences
python cli.py collect --conferences-only

# Custom output file
python cli.py collect --output my_speakers.csv

# Discover new conferences and speakers
python cli.py discover

# Discover conferences only (no speaker scraping)
python cli.py discover --conferences-only

# Custom output for discovered speakers
python cli.py discover --output discovered_speakers.csv

# Filter speakers by criteria
python cli.py filter speakers.csv -o filtered.csv --min-contributions 100 --top 50

# Advanced filtering
python cli.py filter speakers.csv -o python_experts.csv --languages Python --min-repos 10

# Validate email addresses
python cli.py validate speakers_database.csv

# Generate statistics
python cli.py stats speakers_database.csv

# Extract email list
python cli.py emails speakers_database.csv
```

### Utility Commands
```bash
# Validate emails in the database
python utils.py validate_emails speakers_database.csv

# Check GitHub profile accessibility
python utils.py check_github speakers_database.csv

# Generate detailed statistics
python utils.py stats speakers_database.csv

# Create a simple email list
python utils.py emails speakers_database.csv
```

## Output

The tool generates a CSV file with the following columns:
- **Full Name**: Speaker's name
- **Project/Contribution**: Their main project or contribution
- **GitHub Profile**: GitHub profile URL
- **Email Address**: Public email address (if found)
- **Affiliation**: Organization or company
- **Source Link**: Original source where information was found
- **Date Collected**: When the data was collected

## Configuration

### Basic Configuration
Edit `config.py` to customize:
- GitHub search topics
- Conference URLs to scrape
- Minimum repository stars
- Email patterns to search for
- Output file settings

### Advanced Configuration
Copy `config_custom_example.py` to `config_custom.py` for additional options:
- Custom GitHub topics
- Additional conference URLs
- Specific organizations to target
- Domain focus areas

## Data Sources

### GitHub API
- Searches repositories by topics (open-source, linux, foss, etc.)
- Extracts top contributors from popular repositories
- Attempts to find email addresses from commit history
- Collects user profiles and affiliations

### Conference Websites
- FOSDEM speaker pages
- PyCon conference speakers
- Linux conferences
- Open Source Summit speakers
- Other configurable conference sites

## Features in Detail

### Intelligent Deduplication
- Removes duplicate entries based on name similarity
- Merges entries with same GitHub profiles
- Preserves the most complete information

### Data Enhancement
- Attempts to find missing email addresses from commit history
- Cleans and normalizes affiliation data
- Validates GitHub profile URLs

### Rate Limiting
- Respects GitHub API rate limits
- Implements delays between web scraping requests
- Graceful handling of temporary failures

## Privacy and Ethics

This tool only collects publicly available information:
- Public GitHub profiles and repositories
- Public conference speaker listings
- Email addresses that are publicly visible in commits or profiles

Please use this tool responsibly and respect:
- Website terms of service
- API rate limits
- Privacy preferences of individuals
- Applicable data protection laws

## Troubleshooting

### Common Issues

1. **Rate Limiting**: 
   - Add a GitHub token to increase rate limits
   - Reduce the number of topics in config.py

2. **Connection Errors**:
   - Check your internet connection
   - Some conference sites may block automated requests

3. **No Results**:
   - Verify your GitHub token is valid
   - Check that conference URLs are accessible
   - Review configuration settings

### Getting Help

1. Check the error messages - they often contain useful information
2. Verify your configuration in `config.py`
3. Test with a smaller dataset first
4. Check the log output for specific failures

## Contributing

Contributions are welcome! Areas for improvement:
- Additional conference website scrapers
- Better email discovery methods
- Enhanced data validation
- Support for more data sources
- Improved deduplication algorithms

## License

This project is provided as-is for educational and research purposes. Please ensure compliance with all applicable terms of service and privacy laws when using this tool.
