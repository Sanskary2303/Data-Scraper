#!/usr/bin/env python3
"""
Open Source Conference Speaker Database Collector

This script automates the collection of potential speaker information
from GitHub and conference websites.
"""

import pandas as pd
import time
import signal
import sys
import json
from typing import List, Set, Optional
from github_collector import GitHubCollector, Speaker
from conference_scraper import ConferenceScraper
from config2 import OUTPUT_COLUMNS
import os
from dotenv import load_dotenv
from datetime import datetime

class SpeakerCollector:
    """Main orchestrator for collecting speaker information"""
    
    def __init__(self):
        load_dotenv()
        self.github_collector = GitHubCollector()
        self.conference_scraper = ConferenceScraper()
        self.all_speakers: List[Speaker] = []
        self.backup_file = f"speakers_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
    def _signal_handler(self, sig, frame):
        """Handle interruption signals gracefully"""
        print(f"\n🛑 Received signal {sig}. Saving collected data before exiting...")
        self._save_backup()
        if self.all_speakers:
            self.export_to_csv(f"speakers_interrupted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
            print(f"✅ Saved {len(self.all_speakers)} speakers before exiting")
        else:
            print("❌ No data collected yet")
        sys.exit(0)
        
    def _save_backup(self):
        """Save current data as JSON backup"""
        try:
            if self.all_speakers:
                backup_data = [speaker.to_dict() for speaker in self.all_speakers]
                with open(self.backup_file, 'w') as f:
                    json.dump(backup_data, f, indent=2)
                print(f"💾 Backup saved to {self.backup_file}")
        except Exception as e:
            print(f"⚠️  Failed to save backup: {e}")
            
    def _periodic_save(self):
        """Save data periodically during long operations"""
        try:
            if len(self.all_speakers) % 100 == 0 and self.all_speakers:  # Save every 100 speakers
                self._save_backup()
                print(f"💾 Auto-saved {len(self.all_speakers)} speakers")
        except Exception as e:
            print(f"⚠️  Auto-save failed: {e}")
        
    def collect_all_speakers(self) -> None:
        """Collect speakers from all sources"""
        print("=== Open Source Conference Speaker Database Collector ===\n")
        
        try:
            # Collect from GitHub
            print("🔍 Collecting speakers from GitHub...")
            github_speakers = self.github_collector.collect_speakers_from_github()
            self.all_speakers.extend(github_speakers)
            print(f"✅ Collected {len(github_speakers)} speakers from GitHub")
            self._save_backup()  # Save after GitHub collection
            
        except Exception as e:
            print(f"⚠️  GitHub collection failed: {e}")
            print("Continuing with conference collection...")
        
        try:
            # Collect from conferences
            print("\n🌐 Collecting speakers from conference websites...")
            conference_speakers = self.conference_scraper.collect_speakers_from_conferences()
            self.all_speakers.extend(conference_speakers)
            print(f"✅ Collected {len(conference_speakers)} speakers from conferences")
            self._save_backup()  # Save after conference collection
            
        except Exception as e:
            print(f"⚠️  Conference collection failed: {e}")
            print("Continuing with available data...")
        
        print(f"\n📊 Total speakers collected: {len(self.all_speakers)}")
        
    def collect_speakers_from_repo(self, repo_url: str, output_filename: Optional[str] = None) -> None:
        """Collect speakers from a specific GitHub repository"""
        print(f"=== Collecting Speakers from Repository ===")
        print(f"🔗 Repository: {repo_url}\n")
        
        try:
            # Collect from the specific repository
            repo_speakers = self.github_collector.collect_speakers_from_repo_url(repo_url)
            self.all_speakers = repo_speakers  # Replace any existing data
            
            if not repo_speakers:
                print("❌ No speakers found for this repository")
                return
            
            print(f"✅ Collected {len(repo_speakers)} speakers from repository")
            
            # Save backup
            self._save_backup()
            
            # Remove duplicates
            self.deduplicate_speakers()
            
            # Enhance data
            self.enhance_speaker_data()
            
            # Export to CSV
            if not output_filename:
                repo_name = repo_url.split('/')[-1].replace('.git', '')
                output_filename = f"contributors_{repo_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            self.export_to_csv(output_filename)
            
            # Print summary
            self.print_summary()
            
            print(f"\n🎉 Repository speaker collection completed!")
            print(f"📁 Output file: {output_filename}")
            
        except Exception as e:
            print(f"❌ Error collecting speakers from repository: {e}")
            raise

    def deduplicate_speakers(self) -> None:
        """Remove duplicate speakers based on name and GitHub profile"""
        if not os.getenv('DEDUPLICATE_RESULTS', 'true').lower() == 'true':
            return
            
        print("\n🔄 Removing duplicates...")
        seen_names: Set[str] = set()
        seen_github: Set[str] = set()
        unique_speakers: List[Speaker] = []
        skipped_count = 0
        
        for speaker in self.all_speakers:
            try:
                # Skip speakers with invalid names
                if not speaker.full_name or speaker.full_name.strip() == "" or speaker.full_name == "None":
                    skipped_count += 1
                    continue
                    
                # Create a normalized name for comparison
                normalized_name = speaker.full_name.lower().strip()
                github_url = speaker.github_profile.lower().strip() if speaker.github_profile else ""
                
                # Skip if we've seen this exact name or GitHub profile
                duplicate = False
                if normalized_name in seen_names:
                    duplicate = True
                if github_url and github_url in seen_github:
                    duplicate = True
                    
                if not duplicate:
                    unique_speakers.append(speaker)
                    seen_names.add(normalized_name)
                    if github_url:
                        seen_github.add(github_url)
                        
            except Exception as e:
                print(f"⚠️  Error processing speaker {speaker}: {e}")
                skipped_count += 1
                continue
        
        removed_count = len(self.all_speakers) - len(unique_speakers)
        self.all_speakers = unique_speakers
        print(f"✅ Removed {removed_count} duplicates and {skipped_count} invalid entries. Unique speakers: {len(self.all_speakers)}")
        
    def enhance_speaker_data(self) -> None:
        """Enhance speaker data with additional information"""
        print("\n🔧 Enhancing speaker data...")
        
        enhanced_count = 0
        error_count = 0
        
        for i, speaker in enumerate(self.all_speakers):
            try:
                # Periodic save during enhancement
                if i % 50 == 0 and i > 0:
                    self._save_backup()
                    
                # Skip invalid speakers
                if not speaker.full_name or speaker.full_name == "None":
                    continue
                    
                # If we have GitHub profile but missing email, try to get it
                if speaker.github_profile and not speaker.email:
                    username = speaker.github_profile.split('/')[-1]
                    if username and username != "None":
                        # Try to get email from commits across their repositories
                        user_repos_url = f"https://api.github.com/users/{username}/repos"
                        github_collector = GitHubCollector()
                        repos_data = github_collector._make_request(user_repos_url)
                        
                        if repos_data and isinstance(repos_data, list):
                            for repo in repos_data[:3]:  # Check first 3 repos
                                repo_name = repo.get('full_name')
                                if repo_name:
                                    email = github_collector.extract_email_from_commits(repo_name, username)
                                    if email:
                                        speaker.email = email
                                        enhanced_count += 1
                                        break
                
                # Clean up affiliation field
                if speaker.affiliation and speaker.affiliation != "None":
                    # Remove common prefixes and clean up
                    speaker.affiliation = speaker.affiliation.replace('@', '').strip()
                    
            except Exception as e:
                error_count += 1
                if error_count < 10:  # Only print first 10 errors
                    print(f"⚠️  Error enhancing data for {speaker.full_name}: {e}")
                continue
        
        if error_count >= 10:
            print(f"⚠️  ... and {error_count - 10} more enhancement errors")
            
        print(f"✅ Enhanced {enhanced_count} speaker records (with {error_count} errors)")
        
    def export_to_csv(self, filename: Optional[str] = None) -> None:
        """Export speakers to CSV file"""
        if not filename:
            filename = os.getenv('OUTPUT_FILE', 'speakers_database.csv')
            
        print(f"\n💾 Exporting to {filename}...")
        
        # Convert speakers to dictionaries
        data = [speaker.to_dict() for speaker in self.all_speakers]
        
        # Create DataFrame
        df = pd.DataFrame(data, columns=OUTPUT_COLUMNS)
        
        # Sort by name
        df = df.sort_values('Full Name')
        
        # Export to CSV
        df.to_csv(filename, index=False)
        print(f"✅ Exported {len(df)} speakers to {filename}")
        
    def print_summary(self) -> None:
        """Print a summary of collected data"""
        print("\n📈 Collection Summary:")
        print("=" * 50)
        
        total = len(self.all_speakers)
        with_email = sum(1 for s in self.all_speakers if s.email)
        with_github = sum(1 for s in self.all_speakers if s.github_profile)
        with_affiliation = sum(1 for s in self.all_speakers if s.affiliation)
        
        print(f"Total speakers: {total}")
        print(f"With email addresses: {with_email} ({with_email/total*100:.1f}%)")
        print(f"With GitHub profiles: {with_github} ({with_github/total*100:.1f}%)")
        print(f"With affiliations: {with_affiliation} ({with_affiliation/total*100:.1f}%)")
        
        # Top affiliations
        affiliations = [s.affiliation for s in self.all_speakers if s.affiliation]
        if affiliations:
            from collections import Counter
            top_affiliations = Counter(affiliations).most_common(5)
            print(f"\nTop 5 Affiliations:")
            for aff, count in top_affiliations:
                print(f"  {aff}: {count}")

def main():
    """Main function"""
    collector = SpeakerCollector()
    
    try:
        # Collect speakers from all sources
        collector.collect_all_speakers()
        
        # Always save raw data first, before any processing
        if collector.all_speakers:
            raw_filename = f"speakers_raw_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            collector.export_to_csv(raw_filename)
            print(f"💾 Raw data saved to {raw_filename}")
        
        # Remove duplicates
        try:
            collector.deduplicate_speakers()
        except Exception as e:
            print(f"⚠️  Deduplication failed: {e}")
            print("Continuing with raw data...")
        
        # Enhance data
        try:
            collector.enhance_speaker_data()
        except Exception as e:
            print(f"⚠️  Data enhancement failed: {e}")
            print("Continuing with basic data...")
        
        # Export final CSV
        final_filename = f"speakers_database_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        collector.export_to_csv(final_filename)
        
        # Print summary
        collector.print_summary()
        
        print(f"\n🎉 Speaker collection completed successfully!")
        print(f"📁 Final database: {final_filename}")
        
    except KeyboardInterrupt:
        print("\n❌ Process interrupted by user")
    except Exception as e:
        print(f"\n❌ An error occurred: {e}")
        print("Attempting to save collected data...")
        
        # Emergency save
        try:
            if collector.all_speakers:
                emergency_filename = f"speakers_emergency_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                collector.export_to_csv(emergency_filename)
                print(f"💾 Emergency save completed: {emergency_filename}")
            else:
                print("❌ No data to save")
        except Exception as save_error:
            print(f"❌ Emergency save failed: {save_error}")
        
        raise

if __name__ == "__main__":
    main()
