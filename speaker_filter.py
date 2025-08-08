#!/usr/bin/env python3
"""
Speaker Filter - Filter speakers based on GitHub contributions and other criteria

This script provides advanced filtering capabilities for the speaker database.
"""

import pandas as pd
import re
import requests
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import argparse
import os
from dotenv import load_dotenv

class SpeakerFilter:
    """Filter speakers based on various criteria including GitHub contributions"""
    
    def __init__(self):
        load_dotenv()
        self.github_token = os.getenv('GITHUB_TOKEN')
        self.headers = {
            'Authorization': f'token {self.github_token}' if self.github_token else '',
            'Accept': 'application/vnd.github.v3+json'
        }
        
    def _make_github_request(self, url: str) -> Optional[Dict]:
        """Make a request to GitHub API with rate limiting"""
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 403:
                print("⚠️  Rate limited. Waiting...")
                time.sleep(60)
                response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error {response.status_code} for {url}")
                return None
        except Exception as e:
            print(f"Request failed for {url}: {e}")
            return None
    
    def extract_contribution_count(self, contribution_text: str) -> int:
        """Extract contribution count from project/contribution text"""
        if not contribution_text:
            return 0
            
        # Look for patterns like "(123 contributions)" or "123 contributions"
        pattern = r'(\d+)\s+contributions?'
        match = re.search(pattern, contribution_text, re.IGNORECASE)
        
        if match:
            return int(match.group(1))
        return 0
    
    def get_github_user_stats(self, github_url: str) -> Dict:
        """Get detailed GitHub statistics for a user"""
        if not github_url or 'github.com' not in github_url:
            return {}
        
        username = github_url.split('/')[-1]
        if not username:
            return {}
        
        # Get user data
        user_url = f"https://api.github.com/users/{username}"
        user_data = self._make_github_request(user_url)
        
        if not user_data:
            return {}
        
        stats = {
            'username': username,
            'public_repos': user_data.get('public_repos', 0),
            'followers': user_data.get('followers', 0),
            'following': user_data.get('following', 0),
            'created_at': user_data.get('created_at', ''),
            'total_contributions': 0,
            'languages': [],
            'starred_repos': 0
        }
        
        # Get repositories to calculate total contributions and languages
        repos_url = f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated"
        repos_data = self._make_github_request(repos_url)
        
        if repos_data:
            languages = set()
            total_stars = 0
            
            for repo in repos_data:
                if repo.get('language'):
                    languages.add(repo['language'])
                total_stars += repo.get('stargazers_count', 0)
            
            stats['languages'] = list(languages)
            stats['starred_repos'] = total_stars
        
        # Get contribution activity (last year)
        events_url = f"https://api.github.com/users/{username}/events?per_page=100"
        events_data = self._make_github_request(events_url)
        
        if events_data:
            # Count contributions in the last year
            one_year_ago = datetime.now() - timedelta(days=365)
            recent_contributions = 0
            
            for event in events_data:
                event_date = datetime.fromisoformat(event.get('created_at', '').replace('Z', '+00:00'))
                if event_date > one_year_ago:
                    if event.get('type') in ['PushEvent', 'PullRequestEvent', 'IssuesEvent']:
                        recent_contributions += 1
            
            stats['recent_contributions'] = recent_contributions
        
        return stats
    
    def filter_by_contribution_count(self, df: pd.DataFrame, min_contributions: int = 10) -> pd.DataFrame:
        """Filter speakers by minimum contribution count"""
        print(f"🔍 Filtering by minimum {min_contributions} contributions...")
        
        df['contribution_count'] = df['Project/Contribution'].apply(self.extract_contribution_count)
        filtered_df = df[df['contribution_count'] >= min_contributions].copy()
        
        print(f"✅ Filtered from {len(df)} to {len(filtered_df)} speakers")
        return filtered_df
    
    def filter_by_github_activity(self, df: pd.DataFrame, min_repos: int = 5, min_followers: int = 10) -> pd.DataFrame:
        """Filter speakers by GitHub activity metrics"""
        print(f"🔍 Analyzing GitHub profiles for activity...")
        print(f"   Minimum repos: {min_repos}, Minimum followers: {min_followers}")
        
        filtered_speakers = []
        
        for index, row in df.iterrows():
            github_url = row.get('GitHub Profile', '')
            if not github_url:
                continue
            
            stats = self.get_github_user_stats(github_url)
            
            if stats:
                if (stats.get('public_repos', 0) >= min_repos and 
                    stats.get('followers', 0) >= min_followers):
                    
                    # Add GitHub stats to the row
                    row_dict = row.to_dict()
                    row_dict['github_repos'] = stats.get('public_repos', 0)
                    row_dict['github_followers'] = stats.get('followers', 0)
                    row_dict['github_languages'] = ', '.join(stats.get('languages', []))
                    row_dict['account_age_years'] = self._calculate_account_age(stats.get('created_at', ''))
                    
                    filtered_speakers.append(row_dict)
                    print(f"✅ {row['Full Name']}: {stats.get('public_repos', 0)} repos, {stats.get('followers', 0)} followers")
                else:
                    print(f"❌ {row['Full Name']}: {stats.get('public_repos', 0)} repos, {stats.get('followers', 0)} followers")
            
            # Rate limiting
            time.sleep(1)
        
        filtered_df = pd.DataFrame(filtered_speakers)
        print(f"✅ Filtered from {len(df)} to {len(filtered_df)} speakers based on GitHub activity")
        return filtered_df
    
    def filter_by_languages(self, df: pd.DataFrame, languages: List[str]) -> pd.DataFrame:
        """Filter speakers by programming languages"""
        print(f"🔍 Filtering by languages: {', '.join(languages)}")
        
        filtered_speakers = []
        
        for index, row in df.iterrows():
            github_url = row.get('GitHub Profile', '')
            if not github_url:
                continue
            
            stats = self.get_github_user_stats(github_url)
            user_languages = stats.get('languages', [])
            
            # Check if any of the target languages match
            if any(lang.lower() in [ul.lower() for ul in user_languages] for lang in languages):
                row_dict = row.to_dict()
                row_dict['github_languages'] = ', '.join(user_languages)
                filtered_speakers.append(row_dict)
                print(f"✅ {row['Full Name']}: {', '.join(user_languages)}")
            
            time.sleep(1)  # Rate limiting
        
        filtered_df = pd.DataFrame(filtered_speakers)
        print(f"✅ Filtered from {len(df)} to {len(filtered_df)} speakers by language")
        return filtered_df
    
    def filter_by_project_keywords(self, df: pd.DataFrame, keywords: List[str]) -> pd.DataFrame:
        """Filter speakers by keywords in their project contributions"""
        print(f"🔍 Filtering by project keywords: {', '.join(keywords)}")
        
        pattern = '|'.join(keywords)
        filtered_df = df[df['Project/Contribution'].str.contains(pattern, case=False, na=False)].copy()
        
        print(f"✅ Filtered from {len(df)} to {len(filtered_df)} speakers by keywords")
        return filtered_df
    
    def filter_by_company(self, df: pd.DataFrame, companies: List[str]) -> pd.DataFrame:
        """Filter speakers by company/affiliation"""
        print(f"🔍 Filtering by companies: {', '.join(companies)}")
        
        pattern = '|'.join(companies)
        filtered_df = df[df['Affiliation'].str.contains(pattern, case=False, na=False)].copy()
        
        print(f"✅ Filtered from {len(df)} to {len(filtered_df)} speakers by company")
        return filtered_df
    
    def filter_top_contributors(self, df: pd.DataFrame, top_n: int = 50) -> pd.DataFrame:
        """Get top N contributors by contribution count"""
        print(f"🔍 Getting top {top_n} contributors...")
        
        df['contribution_count'] = df['Project/Contribution'].apply(self.extract_contribution_count)
        filtered_df = df.nlargest(top_n, 'contribution_count').copy()
        
        print(f"✅ Selected top {len(filtered_df)} contributors")
        return filtered_df
    
    def _calculate_account_age(self, created_at: str) -> float:
        """Calculate GitHub account age in years"""
        if not created_at:
            return 0
        
        try:
            created_date = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            age = (datetime.now(created_date.tzinfo) - created_date).days / 365.25
            return round(age, 1)
        except:
            return 0
    
    def create_speaker_ranking(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create a ranking system for speakers based on multiple criteria"""
        print("🔍 Creating speaker ranking...")
        
        ranked_speakers = []
        
        for index, row in df.iterrows():
            github_url = row.get('GitHub Profile', '')
            if not github_url:
                continue
            
            stats = self.get_github_user_stats(github_url)
            contribution_count = self.extract_contribution_count(row.get('Project/Contribution', ''))
            
            # Calculate ranking score
            score = 0
            score += contribution_count * 0.3  # 30% weight for direct contributions
            score += stats.get('public_repos', 0) * 0.2  # 20% weight for public repos
            score += stats.get('followers', 0) * 0.2  # 20% weight for followers
            score += len(stats.get('languages', [])) * 5  # 5 points per language
            score += stats.get('starred_repos', 0) * 0.1  # 10% weight for stars received
            
            # Bonus for recent activity
            if stats.get('recent_contributions', 0) > 50:
                score += 50
            
            row_dict = row.to_dict()
            row_dict['ranking_score'] = round(score, 1)
            row_dict['github_repos'] = stats.get('public_repos', 0)
            row_dict['github_followers'] = stats.get('followers', 0)
            row_dict['github_languages'] = ', '.join(stats.get('languages', []))
            row_dict['contribution_count'] = contribution_count
            
            ranked_speakers.append(row_dict)
            print(f"📊 {row['Full Name']}: Score {score:.1f}")
            
            time.sleep(1)  # Rate limiting
        
        ranked_df = pd.DataFrame(ranked_speakers)
        ranked_df = ranked_df.sort_values('ranking_score', ascending=False)
        
        print(f"✅ Created ranking for {len(ranked_df)} speakers")
        return ranked_df

def main():
    """Main function with command line interface"""
    parser = argparse.ArgumentParser(description='Filter speakers based on GitHub contributions and other criteria')
    parser.add_argument('input_file', help='Input CSV file with speaker data')
    parser.add_argument('--output', '-o', help='Output CSV file', required=True)
    
    # Filtering options
    parser.add_argument('--min-contributions', type=int, default=0, help='Minimum GitHub contributions')
    parser.add_argument('--min-repos', type=int, default=0, help='Minimum public repositories')
    parser.add_argument('--min-followers', type=int, default=0, help='Minimum GitHub followers')
    parser.add_argument('--languages', nargs='+', help='Filter by programming languages')
    parser.add_argument('--keywords', nargs='+', help='Filter by project keywords')
    parser.add_argument('--companies', nargs='+', help='Filter by company/affiliation')
    parser.add_argument('--top', type=int, help='Get top N contributors')
    parser.add_argument('--ranking', action='store_true', help='Create speaker ranking')
    
    args = parser.parse_args()
    
    # Load data
    print(f"📂 Loading speaker data from {args.input_file}...")
    df = pd.read_csv(args.input_file)
    print(f"✅ Loaded {len(df)} speakers")
    
    # Initialize filter
    filter_tool = SpeakerFilter()
    
    # Apply filters
    filtered_df = df.copy()
    
    if args.min_contributions > 0:
        filtered_df = filter_tool.filter_by_contribution_count(filtered_df, args.min_contributions)
    
    if args.min_repos > 0 or args.min_followers > 0:
        filtered_df = filter_tool.filter_by_github_activity(filtered_df, args.min_repos, args.min_followers)
    
    if args.languages:
        filtered_df = filter_tool.filter_by_languages(filtered_df, args.languages)
    
    if args.keywords:
        filtered_df = filter_tool.filter_by_project_keywords(filtered_df, args.keywords)
    
    if args.companies:
        filtered_df = filter_tool.filter_by_company(filtered_df, args.companies)
    
    if args.top:
        filtered_df = filter_tool.filter_top_contributors(filtered_df, args.top)
    
    if args.ranking:
        filtered_df = filter_tool.create_speaker_ranking(filtered_df)
    
    # Save results
    filtered_df.to_csv(args.output, index=False)
    print(f"\n💾 Saved {len(filtered_df)} filtered speakers to {args.output}")
    
    # Print summary
    if len(filtered_df) > 0:
        print(f"\n📊 Filter Results Summary:")
        print(f"Total speakers: {len(filtered_df)}")
        
        if 'contribution_count' in filtered_df.columns:
            avg_contributions = filtered_df['contribution_count'].mean()
            print(f"Average contributions: {avg_contributions:.1f}")
        
        if 'github_repos' in filtered_df.columns:
            avg_repos = filtered_df['github_repos'].mean()
            print(f"Average repositories: {avg_repos:.1f}")
        
        if 'github_followers' in filtered_df.columns:
            avg_followers = filtered_df['github_followers'].mean()
            print(f"Average followers: {avg_followers:.1f}")

if __name__ == "__main__":
    main()
