import requests
import asyncio
import aiohttp
import time
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from config import *
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class Speaker:
    """Data class to represent a potential speaker"""
    full_name: str
    project_contribution: str = ""
    github_profile: str = ""
    email: str = ""
    affiliation: str = ""
    source_link: str = ""
    
    def to_dict(self) -> Dict[str, str]:
        return {
            'Full Name': self.full_name,
            'Project/Contribution': self.project_contribution,
            'GitHub Profile': self.github_profile,
            'Email Address': self.email,
            'Affiliation': self.affiliation,
            'Source Link': self.source_link,
            'Date Collected': time.strftime('%Y-%m-%d')
        }

class GitHubCollector:
    """Collects speaker information from GitHub API"""
    
    def __init__(self):
        self.token = os.getenv('GITHUB_TOKEN')
        self.headers = {
            'Authorization': f'token {self.token}' if self.token else '',
            'Accept': 'application/vnd.github.v3+json'
        }
        self.base_url = 'https://api.github.com'
        
    def _make_request(self, url: str) -> Optional[Dict]:
        """Make a request to GitHub API with rate limiting"""
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 403:
                print(f"Rate limited. Waiting...")
                time.sleep(60)  # Wait 1 minute for rate limit reset
                response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error {response.status_code}: {response.text}")
                return None
        except Exception as e:
            print(f"Request failed: {e}")
            return None
    
    def search_repositories(self, topic: str, min_stars: int = MIN_REPO_STARS) -> List[Dict]:
        """Search for repositories by topic"""
        print(f"Searching repositories for topic: {topic}")
        url = f"{self.base_url}/search/repositories"
        params = {
            'q': f'topic:{topic} stars:>={min_stars}',
            'sort': 'stars',
            'order': 'desc',
            'per_page': 30
        }
        
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            return response.json().get('items', [])
        return []
    
    def get_repository_contributors(self, repo_full_name: str) -> List[Dict]:
        """Get contributors for a repository, sorted by contributions"""
        url = f"{self.base_url}/repos/{repo_full_name}/contributors"
        
        # Get more contributors and sort by contributions
        all_contributors = []
        page = 1
        per_page = 100  # Max allowed by GitHub API
        max_pages = 3   # Get up to 300 contributors
        
        while page <= max_pages:
            params = {
                'per_page': per_page,
                'page': page
            }
            
            page_url = f"{url}?per_page={per_page}&page={page}"
            data = self._make_request(page_url)
            
            if not data or not isinstance(data, list) or len(data) == 0:
                break
                
            all_contributors.extend(data)
            page += 1
            
            # If we got less than per_page, we've reached the end
            if len(data) < per_page:
                break
        
        # Sort by contributions (descending) and take the top contributors
        sorted_contributors = sorted(all_contributors, 
                                   key=lambda x: x.get('contributions', 0), 
                                   reverse=True)
        
        # Return top contributors up to MAX_CONTRIBUTORS_PER_REPO
        return sorted_contributors[:MAX_CONTRIBUTORS_PER_REPO]
    
    def get_repository_maintainers(self, repo_full_name: str) -> List[Dict]:
        """Get repository maintainers and key contributors"""
        maintainers = []
        
        try:
            # Get repository details to find owner
            repo_url = f"{self.base_url}/repos/{repo_full_name}"
            repo_data = self._make_request(repo_url)
            
            if repo_data:
                # Add repository owner as a key person
                owner = repo_data.get('owner', {})
                if owner.get('login') and owner.get('type') == 'User':
                    maintainers.append({
                        'login': owner['login'],
                        'contributions': 999999,  # High number to prioritize owner
                        'type': 'owner'
                    })
            
            # Get collaborators (requires special permissions, might fail)
            try:
                collab_url = f"{self.base_url}/repos/{repo_full_name}/collaborators"
                collaborators = self._make_request(collab_url)
                
                if collaborators and isinstance(collaborators, list):
                    for collab in collaborators[:5]:  # Top 5 collaborators
                        if collab.get('login'):
                            maintainers.append({
                                'login': collab['login'],
                                'contributions': 100000,  # High number for collaborators
                                'type': 'collaborator'
                            })
            except:
                # Collaborators API often requires special permissions
                pass
                
        except Exception as e:
            print(f"    Warning: Could not get maintainers for {repo_full_name}: {e}")
        
        return maintainers
    
    def filter_significant_contributors(self, contributors: List[Dict], repo_name: str) -> List[Dict]:
        """Filter contributors to get only significant ones"""
        if not contributors:
            return []
        
        # Calculate thresholds based on top contributor
        max_contributions = max(c.get('contributions', 0) for c in contributors)
        
        # Different thresholds based on project size
        if max_contributions > 10000:
            min_threshold = 100  # Large projects
        elif max_contributions > 1000:
            min_threshold = 50   # Medium projects
        else:
            min_threshold = 10   # Small projects
        
        # Filter contributors
        significant = []
        for contributor in contributors:
            contributions = contributor.get('contributions', 0)
            
            # Include if:
            # 1. Has significant contributions
            # 2. Is in top 20% of contributors
            # 3. Is owner/maintainer
            if (contributions >= min_threshold or 
                contributions >= max_contributions * 0.2 or
                contributor.get('type') in ['owner', 'collaborator']):
                significant.append(contributor)
        
        # Ensure we have at least some contributors
        if len(significant) < 3 and len(contributors) >= 3:
            # Take top 3 if filtering was too aggressive
            significant = sorted(contributors, 
                               key=lambda x: x.get('contributions', 0), 
                               reverse=True)[:3]
        
        return significant[:MAX_CONTRIBUTORS_PER_REPO]
    
    def get_user_details(self, username: str) -> Optional[Dict]:
        """Get detailed user information"""
        url = f"{self.base_url}/users/{username}"
        return self._make_request(url)
    
    def extract_email_from_commits(self, repo_full_name: str, username: str) -> Optional[str]:
        """Try to extract email from recent commits"""
        url = f"{self.base_url}/repos/{repo_full_name}/commits"
        params = {'author': username, 'per_page': 10}
        
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            commits = response.json()
            for commit in commits:
                if 'commit' in commit and 'author' in commit['commit']:
                    email = commit['commit']['author'].get('email')
                    if email and not email.endswith('noreply.github.com'):
                        return email
        return None
    
    def collect_speakers_from_github(self) -> List[Speaker]:
        """Main method to collect speakers from GitHub"""
        speakers = []
        
        for topic in GITHUB_TOPICS:
            print(f"\nProcessing topic: {topic}")
            repos = self.search_repositories(topic)
            
            for repo in repos:
                repo_name = repo['full_name']
                repo_url = repo['html_url']
                print(f"  Processing repository: {repo_name}")
                
                # Get all contributors (sorted by contributions)
                contributors = self.get_repository_contributors(repo_name)
                
                # Get maintainers/owners
                maintainers = self.get_repository_maintainers(repo_name)
                
                # Combine and deduplicate
                all_people = []
                seen_usernames = set()
                
                # Add maintainers first (highest priority)
                for maintainer in maintainers:
                    if maintainer['login'] not in seen_usernames:
                        all_people.append(maintainer)
                        seen_usernames.add(maintainer['login'])
                
                # Add contributors
                for contributor in contributors:
                    if contributor['login'] not in seen_usernames:
                        all_people.append(contributor)
                        seen_usernames.add(contributor['login'])
                
                # Filter for significant contributors only
                significant_contributors = self.filter_significant_contributors(all_people, repo['name'])
                
                print(f"    Found {len(contributors)} total contributors, processing {len(significant_contributors)} significant ones")
                
                for contributor in significant_contributors:
                    username = contributor['login']
                    contributions = contributor.get('contributions', 0)
                    contributor_type = contributor.get('type', 'contributor')
                    
                    user_details = self.get_user_details(username)
                    
                    if user_details:
                        # Skip users without valid names
                        user_name = user_details.get('name') or username
                        if not user_name or user_name.strip() == "" or user_name == "None":
                            print(f"    Skipped: {username} (no valid name)")
                            continue
                            
                        # Extract email from commits if not available in profile
                        email = user_details.get('email', '')
                        if not email:
                            email = self.extract_email_from_commits(repo_name, username) or ''
                        
                        # Clean up company/affiliation
                        company = user_details.get('company', '')
                        if company and company != "None":
                            company = company.strip('@').strip()
                        else:
                            company = ''
                        
                        # Create more descriptive contribution text
                        if contributor_type == 'owner':
                            contribution_text = f"Owner/Creator of {repo['name']} ({contributions} contributions)"
                        elif contributor_type == 'collaborator':
                            contribution_text = f"Maintainer of {repo['name']} ({contributions} contributions)"
                        else:
                            contribution_text = f"Top contributor to {repo['name']} ({contributions} contributions)"
                        
                        speaker = Speaker(
                            full_name=user_name,
                            project_contribution=contribution_text,
                            github_profile=user_details['html_url'],
                            email=email,
                            affiliation=company,
                            source_link=repo_url
                        )
                        speakers.append(speaker)
                        print(f"    Added: {speaker.full_name} ({contributions} contributions, {contributor_type})")
                    else:
                        print(f"    Skipped: {username} (no user details)")
                
                # Rate limiting
                time.sleep(int(os.getenv('GITHUB_RATE_LIMIT_DELAY', 1)))
        
        return speakers
    
    def collect_speakers_from_repo_url(self, repo_url: str) -> List[Speaker]:
        """Collect speakers from a specific GitHub repository URL"""
        speakers = []
        
        # Extract owner/repo from URL
        repo_full_name = self._extract_repo_name_from_url(repo_url)
        if not repo_full_name:
            print(f"❌ Invalid GitHub repository URL: {repo_url}")
            return speakers
            
        print(f"🔍 Processing repository: {repo_full_name}")
        
        try:
            # Get repository details
            repo_url_api = f"{self.base_url}/repos/{repo_full_name}"
            repo_data = self._make_request(repo_url_api)
            
            if not repo_data:
                print(f"❌ Could not fetch repository data for {repo_full_name}")
                return speakers
            
            # Get all contributors (sorted by contributions)
            contributors = self.get_repository_contributors(repo_full_name)
            
            # Get maintainers/owners
            maintainers = self.get_repository_maintainers(repo_full_name)
            
            # Combine and deduplicate
            all_people = []
            seen_usernames = set()
            
            # Add maintainers first (highest priority)
            for maintainer in maintainers:
                if maintainer['login'] not in seen_usernames:
                    all_people.append(maintainer)
                    seen_usernames.add(maintainer['login'])
            
            # Add contributors
            for contributor in contributors:
                if contributor['login'] not in seen_usernames:
                    all_people.append(contributor)
                    seen_usernames.add(contributor['login'])
            
            # Filter for significant contributors only
            significant_contributors = self.filter_significant_contributors(all_people, repo_data['name'])
            
            print(f"📊 Found {len(contributors)} total contributors, processing {len(significant_contributors)} significant ones")
            
            for contributor in significant_contributors:
                username = contributor['login']
                contributions = contributor.get('contributions', 0)
                contributor_type = contributor.get('type', 'contributor')
                
                user_details = self.get_user_details(username)
                
                if user_details:
                    # Skip users without valid names
                    user_name = user_details.get('name') or username
                    if not user_name or user_name.strip() == "" or user_name == "None":
                        print(f"    ⏭️  Skipped: {username} (no valid name)")
                        continue
                        
                    # Extract email from commits if not available in profile
                    email = user_details.get('email', '')
                    if not email:
                        email = self.extract_email_from_commits(repo_full_name, username) or ''
                    
                    # Clean up company/affiliation
                    company = user_details.get('company', '')
                    if company and company != "None":
                        company = company.strip('@').strip()
                    else:
                        company = ''
                    
                    # Create more descriptive contribution text
                    if contributor_type == 'owner':
                        contribution_text = f"Owner/Creator of {repo_data['name']} ({contributions} contributions)"
                    elif contributor_type == 'collaborator':
                        contribution_text = f"Maintainer of {repo_data['name']} ({contributions} contributions)"
                    else:
                        contribution_text = f"Top contributor to {repo_data['name']} ({contributions} contributions)"
                    
                    speaker = Speaker(
                        full_name=user_name,
                        project_contribution=contribution_text,
                        github_profile=user_details['html_url'],
                        email=email,
                        affiliation=company,
                        source_link=repo_url
                    )
                    speakers.append(speaker)
                    print(f"    ✅ Added: {speaker.full_name} ({contributions} contributions, {contributor_type})")
                else:
                    print(f"    ⏭️  Skipped: {username} (no user details)")
            
            print(f"🎉 Successfully collected {len(speakers)} speakers from {repo_full_name}")
            
        except Exception as e:
            print(f"❌ Error processing repository {repo_full_name}: {e}")
        
        return speakers
    
    def collect_speakers_from_org_url(self, org_url: str, max_repos: int = 20) -> List[Speaker]:
        """Collect speakers from a GitHub organization URL"""
        speakers = []
        
        # Extract organization name from URL
        org_name = self._extract_org_name_from_url(org_url)
        if not org_name:
            print(f"❌ Invalid GitHub organization URL: {org_url}")
            return speakers
            
        print(f"🏢 Processing organization: {org_name}")
        
        try:
            # Get organization details
            org_url_api = f"{self.base_url}/orgs/{org_name}"
            org_data = self._make_request(org_url_api)
            
            if not org_data:
                print(f"❌ Could not fetch organization data for {org_name}")
                return speakers
            
            print(f"📊 Organization: {org_data.get('name', org_name)} ({org_data.get('public_repos', 0)} public repos)")
            
            # Get organization repositories
            repos = self.get_organization_repositories(org_name, max_repos)
            
            if not repos:
                print(f"❌ No repositories found for organization {org_name}")
                return speakers
            
            print(f"🔍 Processing {len(repos)} repositories from {org_name}")
            
            # Collect contributors from all repos
            all_contributors = {}  # username -> contributor data
            
            for repo in repos:
                repo_name = repo['full_name']
                print(f"  📁 Processing repository: {repo['name']}")
                
                # Get contributors for this repo
                contributors = self.get_repository_contributors(repo_name)
                maintainers = self.get_repository_maintainers(repo_name)
                
                # Combine contributors and maintainers
                repo_people = []
                seen_usernames = set()
                
                # Add maintainers first
                for maintainer in maintainers:
                    if maintainer['login'] not in seen_usernames:
                        repo_people.append(maintainer)
                        seen_usernames.add(maintainer['login'])
                
                # Add contributors
                for contributor in contributors:
                    if contributor['login'] not in seen_usernames:
                        repo_people.append(contributor)
                        seen_usernames.add(contributor['login'])
                
                # Filter significant contributors
                significant = self.filter_significant_contributors(repo_people, repo['name'])
                
                # Aggregate contributor data across repos
                for person in significant:
                    username = person['login']
                    contributions = person.get('contributions', 0)
                    
                    if username in all_contributors:
                        # Update existing contributor
                        all_contributors[username]['total_contributions'] += contributions
                        all_contributors[username]['repos'].append({
                            'name': repo['name'],
                            'contributions': contributions,
                            'type': person.get('type', 'contributor')
                        })
                    else:
                        # New contributor
                        all_contributors[username] = {
                            'login': username,
                            'total_contributions': contributions,
                            'repos': [{
                                'name': repo['name'],
                                'contributions': contributions,
                                'type': person.get('type', 'contributor')
                            }],
                            'highest_role': person.get('type', 'contributor')
                        }
                
                print(f"    ✅ Found {len(significant)} significant contributors")
                
                # Rate limiting between repos
                time.sleep(int(os.getenv('GITHUB_RATE_LIMIT_DELAY', 1)))
            
            # Sort contributors by total contributions and get top ones
            sorted_contributors = sorted(
                all_contributors.values(), 
                key=lambda x: x['total_contributions'], 
                reverse=True
            )
            
            # Take top contributors (limit to prevent too many API calls)
            top_contributors = sorted_contributors[:50]  # Top 50 contributors across org
            
            print(f"🔝 Processing top {len(top_contributors)} contributors across organization")
            
            # Create Speaker objects for top contributors
            for contributor_data in top_contributors:
                username = contributor_data['login']
                total_contributions = contributor_data['total_contributions']
                repos_contributed = contributor_data['repos']
                
                user_details = self.get_user_details(username)
                
                if user_details:
                    # Skip users without valid names
                    user_name = user_details.get('name') or username
                    if not user_name or user_name.strip() == "" or user_name == "None":
                        print(f"    ⏭️  Skipped: {username} (no valid name)")
                        continue
                    
                    # Extract email
                    email = user_details.get('email', '')
                    if not email and repos_contributed:
                        # Try to get email from their top contributed repo
                        top_repo = max(repos_contributed, key=lambda x: x['contributions'])
                        repo_full_name = f"{org_name}/{top_repo['name']}"
                        email = self.extract_email_from_commits(repo_full_name, username) or ''
                    
                    # Clean up company/affiliation
                    company = user_details.get('company', '')
                    if company and company != "None":
                        company = company.strip('@').strip()
                    else:
                        company = ''
                    
                    # Create contribution description
                    repo_names = [r['name'] for r in repos_contributed]
                    if len(repo_names) == 1:
                        contribution_text = f"Top contributor to {repo_names[0]} ({total_contributions} contributions) in {org_name}"
                    else:
                        contribution_text = f"Top contributor across {len(repo_names)} repos in {org_name} ({total_contributions} total contributions): {', '.join(repo_names[:3])}"
                        if len(repo_names) > 3:
                            contribution_text += f" and {len(repo_names) - 3} more"
                    
                    speaker = Speaker(
                        full_name=user_name,
                        project_contribution=contribution_text,
                        github_profile=user_details['html_url'],
                        email=email,
                        affiliation=company,
                        source_link=org_url
                    )
                    speakers.append(speaker)
                    print(f"    ✅ Added: {speaker.full_name} ({total_contributions} total contributions across {len(repos_contributed)} repos)")
                else:
                    print(f"    ⏭️  Skipped: {username} (no user details)")
            
            print(f"🎉 Successfully collected {len(speakers)} speakers from organization {org_name}")
            
        except Exception as e:
            print(f"❌ Error processing organization {org_name}: {e}")
        
        return speakers
    
    def get_organization_repositories(self, org_name: str, max_repos: int = 20) -> List[Dict]:
        """Get repositories for an organization, sorted by stars"""
        repos = []
        
        try:
            url = f"{self.base_url}/orgs/{org_name}/repos"
            params = {
                'type': 'public',
                'sort': 'updated',  # Most recently updated first
                'per_page': max_repos
            }
            
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code == 200:
                all_repos = response.json()
                
                # Sort by stars and take top repositories
                sorted_repos = sorted(all_repos, key=lambda x: x.get('stargazers_count', 0), reverse=True)
                repos = sorted_repos[:max_repos]
                
                print(f"📊 Found {len(repos)} repositories for organization {org_name}")
            else:
                print(f"❌ Error fetching repositories for {org_name}: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Error getting repositories for organization {org_name}: {e}")
        
        return repos
    
    def _extract_repo_name_from_url(self, url: str) -> Optional[str]:
        """Extract owner/repo from GitHub URL"""
        import re
        
        # Handle different GitHub URL formats
        patterns = [
            r'github\.com/([^/]+/[^/]+?)(?:\.git)?/?$',  # https://github.com/owner/repo or https://github.com/owner/repo.git
            r'github\.com/([^/]+/[^/]+)',  # Any other github.com URL with owner/repo
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                repo_path = match.group(1)
                # Remove any trailing .git or /
                repo_path = repo_path.rstrip('/').replace('.git', '')
                return repo_path
                
        return None
    
    def _extract_org_name_from_url(self, url: str) -> Optional[str]:
        """Extract organization name from GitHub URL"""
        import re
        
        # Handle different GitHub organization URL formats
        patterns = [
            r'github\.com/([^/]+)/?$',  # https://github.com/orgname
            r'github\.com/orgs/([^/]+)',  # https://github.com/orgs/orgname
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                org_name = match.group(1)
                # Make sure it's not a user profile with additional paths
                if '/' not in org_name:
                    return org_name
                    
        return None
