# Configuration settings for the speaker collector

# GitHub API settings
GITHUB_TOPICS = [
    'open-source',
    'linux',
    'foss',
    'free-software',
    'opensource',
    'python',
    'javascript',
    'rust',
    'go',
    'kubernetes',
    'docker',
    'machine-learning',
    'artificial-intelligence'
]

# Minimum stars for repositories to consider
MIN_REPO_STARS = 100

# Maximum number of contributors per repository (increased to get more top contributors)
MAX_CONTRIBUTORS_PER_REPO = 20

# Conference speaker pages to scrape
CONFERENCE_URLS = {
    'FOSDEM 2024': 'https://fosdem.org/2024/schedule/speakers/',
    'PyCon US 2024': 'https://us.pycon.org/2024/speakers/',
    'LinuxConf Australia': 'https://linux.conf.au/speakers/',
    'Open Source Summit': 'https://events.linuxfoundation.org/open-source-summit-north-america/program/speakers/'
}

# Email patterns to look for
EMAIL_PATTERNS = [
    r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
    r'mailto:([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
]

# Common social profiles to check
SOCIAL_PLATFORMS = {
    'twitter': 'https://twitter.com/',
    'linkedin': 'https://linkedin.com/in/',
    'mastodon': 'https://mastodon.social/@'
}

# Output file settings
OUTPUT_COLUMNS = [
    'Full Name',
    'Project/Contribution',
    'GitHub Profile',
    'Email Address',
    'Affiliation',
    'Source Link',
    'Date Collected'
]
