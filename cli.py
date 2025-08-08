#!/usr/bin/env python3
"""
Command Line Interface for the Speaker Collector Tool
"""

import argparse
import sys
import os
from pathlib import Path
from speaker_collector import SpeakerCollector
from utils import validate_emails, check_github_profiles, generate_statistics, create_email_list

def create_parser():
    """Create argument parser"""
    parser = argparse.ArgumentParser(
        description='Open Source Conference Speaker Database Collector',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s collect                    # Collect speakers from all sources
  %(prog)s collect --github-only      # Collect only from GitHub
  %(prog)s collect --conferences-only # Collect only from conferences
  %(prog)s collect --output custom.csv # Custom output file
  %(prog)s validate speakers.csv      # Validate email addresses
  %(prog)s stats speakers.csv         # Generate statistics
  %(prog)s emails speakers.csv        # Extract email list
  %(prog)s filter speakers.csv -o top_speakers.csv --min-contributions 50 --top 20
  %(prog)s filter speakers.csv -o python_experts.csv --languages Python --min-repos 10
  %(prog)s discover                   # Discover new conferences and speakers
  %(prog)s discover --conferences-only # Only discover conferences, don't scrape speakers
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Collect command
    collect_parser = subparsers.add_parser('collect', help='Collect speaker data')
    collect_parser.add_argument('--github-only', action='store_true',
                               help='Collect only from GitHub API')
    collect_parser.add_argument('--conferences-only', action='store_true',
                               help='Collect only from conference websites')
    collect_parser.add_argument('--no-dedupe', action='store_true',
                               help='Skip deduplication step')
    collect_parser.add_argument('--no-enhance', action='store_true',
                               help='Skip data enhancement step')
    collect_parser.add_argument('--output', '-o', default='speakers_database.csv',
                               help='Output CSV file (default: speakers_database.csv)')
    
    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate speaker data')
    validate_parser.add_argument('file', help='CSV file to validate')
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Generate statistics')
    stats_parser.add_argument('file', help='CSV file to analyze')
    
    # Emails command
    emails_parser = subparsers.add_parser('emails', help='Extract email addresses')
    emails_parser.add_argument('file', help='CSV file to process')
    emails_parser.add_argument('--output', '-o', default='speaker_emails.txt',
                              help='Output text file (default: speaker_emails.txt)')
    
    # GitHub command
    github_parser = subparsers.add_parser('check-github', help='Check GitHub profiles')
    github_parser.add_argument('file', help='CSV file to check')
    
    # Filter command
    filter_parser = subparsers.add_parser('filter', help='Filter speakers by contributions and other criteria')
    filter_parser.add_argument('file', help='CSV file to filter')
    filter_parser.add_argument('--output', '-o', required=True, help='Output CSV file')
    filter_parser.add_argument('--min-contributions', type=int, default=0, help='Minimum GitHub contributions')
    filter_parser.add_argument('--min-repos', type=int, default=0, help='Minimum public repositories')
    filter_parser.add_argument('--min-followers', type=int, default=0, help='Minimum GitHub followers')
    filter_parser.add_argument('--languages', nargs='+', help='Filter by programming languages (e.g., Python JavaScript)')
    filter_parser.add_argument('--keywords', nargs='+', help='Filter by project keywords (e.g., kubernetes docker)')
    filter_parser.add_argument('--companies', nargs='+', help='Filter by company/affiliation (e.g., Google Microsoft)')
    filter_parser.add_argument('--top', type=int, help='Get top N contributors')
    filter_parser.add_argument('--ranking', action='store_true', help='Create speaker ranking with scores')
    
    # Discover command
    discover_parser = subparsers.add_parser('discover', help='Discover new conferences and speakers')
    discover_parser.add_argument('--conferences-only', action='store_true', 
                                help='Only discover conferences, don\'t scrape speakers')
    discover_parser.add_argument('--output', '-o', default='discovered_speakers.csv',
                                help='Output CSV file for speakers (default: discovered_speakers.csv)')
    discover_parser.add_argument('--conferences-output', default='discovered_conferences.json',
                                help='Output JSON file for conferences (default: discovered_conferences.json)')
    
    # Setup command
    setup_parser = subparsers.add_parser('setup', help='Run setup and configuration')
    
    return parser

def handle_collect(args):
    """Handle collect command"""
    print("🚀 Starting speaker collection...")
    
    # Check for GitHub token if using GitHub
    if not args.conferences_only:
        github_token = os.getenv('GITHUB_TOKEN')
        if not github_token:
            print("⚠️  No GitHub token found. Collection will be rate-limited.")
            print("   See GITHUB_TOKEN_GUIDE.md for setup instructions.")
            response = input("Continue anyway? (y/N): ")
            if response.lower() != 'y':
                return
    
    collector = SpeakerCollector()
    
    try:
        # Modified collection based on flags
        if args.github_only:
            print("🔍 Collecting from GitHub only...")
            github_speakers = collector.github_collector.collect_speakers_from_github()
            collector.all_speakers = github_speakers
        elif args.conferences_only:
            print("🌐 Collecting from conferences only...")
            conference_speakers = collector.conference_scraper.collect_speakers_from_conferences()
            collector.all_speakers = conference_speakers
        else:
            collector.collect_all_speakers()
        
        # Deduplication
        if not args.no_dedupe:
            collector.deduplicate_speakers()
        
        # Enhancement
        if not args.no_enhance and not args.conferences_only:
            collector.enhance_speaker_data()
        
        # Export
        collector.export_to_csv(args.output)
        
        # Summary
        collector.print_summary()
        
        print(f"\n🎉 Collection completed! Results saved to {args.output}")
        
    except KeyboardInterrupt:
        print("\n❌ Collection interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during collection: {e}")
        raise

def handle_validate(args):
    """Handle validate command"""
    if not Path(args.file).exists():
        print(f"❌ File not found: {args.file}")
        return
    
    validate_emails(args.file)

def handle_stats(args):
    """Handle stats command"""
    if not Path(args.file).exists():
        print(f"❌ File not found: {args.file}")
        return
    
    generate_statistics(args.file)

def handle_emails(args):
    """Handle emails command"""
    if not Path(args.file).exists():
        print(f"❌ File not found: {args.file}")
        return
    
    create_email_list(args.file, args.output)

def handle_filter(args):
    """Handle filter command"""
    if not Path(args.file).exists():
        print(f"❌ File not found: {args.file}")
        return
    
    try:
        from speaker_filter import SpeakerFilter
        import pandas as pd
        
        # Load data
        print(f"📂 Loading speaker data from {args.file}...")
        df = pd.read_csv(args.file)
        print(f"✅ Loaded {len(df)} speakers")
        
        # Initialize filter
        filter_tool = SpeakerFilter()
        filtered_df = df.copy()
        
        # Apply filters based on arguments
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
        
    except ImportError:
        print("❌ speaker_filter module not found")
    except Exception as e:
        print(f"❌ Error during filtering: {e}")

def handle_discover(args):
    """Handle discover command"""
    try:
        from conference_discovery import ConferenceDiscovery
        import pandas as pd
        from datetime import datetime
        
        print("🔍 Starting conference discovery...")
        discovery = ConferenceDiscovery()
        
        # Discover conferences
        conferences = discovery.discover_conferences_from_listings()
        
        if conferences:
            print(f"\n✅ Discovered {len(conferences)} conferences")
            
            # Save discovered conferences
            discovery.save_discovered_conferences(conferences, args.conferences_output)
            
            # Show sample of discovered conferences
            print("\n📋 Sample of discovered conferences:")
            for i, conf in enumerate(conferences[:10], 1):
                print(f"  {i:2d}. {conf['name'][:60]}... ({conf['source']})")
            
            if not args.conferences_only and len(conferences) > 0:
                print(f"\n🎤 Scraping speakers from discovered conferences...")
                speakers = discovery.scrape_discovered_conferences(conferences)
                
                if speakers:
                    # Save speakers to CSV
                    speaker_data = [speaker.to_dict() for speaker in speakers]
                    df = pd.DataFrame(speaker_data)
                    
                    df.to_csv(args.output, index=False)
                    
                    print(f"\n🎉 Found {len(speakers)} speakers from discovered conferences!")
                    print(f"💾 Saved speakers to: {args.output}")
                    print(f"💾 Saved conferences to: {args.conferences_output}")
                    
                    # Print summary
                    if len(speakers) > 0:
                        print(f"\n📊 Discovery Summary:")
                        print(f"Conferences discovered: {len(conferences)}")
                        print(f"Speakers found: {len(speakers)}")
                        
                        # Count speakers by source
                        sources = {}
                        for speaker in speakers:
                            source = getattr(speaker, 'source_link', 'Unknown')
                            domain = source.split('/')[2] if '/' in source else 'Unknown'
                            sources[domain] = sources.get(domain, 0) + 1
                        
                        print(f"Top conference sources:")
                        for domain, count in sorted(sources.items(), key=lambda x: x[1], reverse=True)[:5]:
                            print(f"  {domain}: {count} speakers")
                            
                else:
                    print("\n❌ No speakers found from discovered conferences")
            else:
                print(f"\n💾 Saved {len(conferences)} conferences to: {args.conferences_output}")
        else:
            print("❌ No conferences discovered")
            
    except ImportError:
        print("❌ Conference discovery module not found")
    except Exception as e:
        print(f"❌ Error during discovery: {e}")
        raise

def handle_check_github(args):
    """Handle check-github command"""
    if not Path(args.file).exists():
        print(f"❌ File not found: {args.file}")
        return
    
    check_github_profiles(args.file)

def handle_setup(args):
    """Handle setup command"""
    try:
        import setup
        setup.main()
    except ImportError:
        print("❌ Setup script not found")

def main():
    """Main CLI function"""
    parser = create_parser()
    
    if len(sys.argv) == 1:
        parser.print_help()
        return
    
    args = parser.parse_args()
    
    # Load environment variables
    if Path('.env').exists():
        from dotenv import load_dotenv
        load_dotenv()
    
    # Route to appropriate handler
    if args.command == 'collect':
        handle_collect(args)
    elif args.command == 'validate':
        handle_validate(args)
    elif args.command == 'stats':
        handle_stats(args)
    elif args.command == 'emails':
        handle_emails(args)
    elif args.command == 'filter':
        handle_filter(args)
    elif args.command == 'discover':
        handle_discover(args)
    elif args.command == 'check-github':
        handle_check_github(args)
    elif args.command == 'setup':
        handle_setup(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
