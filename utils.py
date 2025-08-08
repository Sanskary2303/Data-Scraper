#!/usr/bin/env python3
"""
Utility functions for the speaker collector
"""

import pandas as pd
import requests
import re
from typing import List, Dict
import csv

def validate_emails(csv_file: str) -> None:
    """Validate email addresses in the CSV file"""
    print("🔍 Validating email addresses...")
    
    df = pd.read_csv(csv_file)
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    valid_emails = 0
    invalid_emails = []
    
    for index, row in df.iterrows():
        email = row.get('Email Address', '')
        if email:
            if re.match(email_pattern, email):
                valid_emails += 1
            else:
                invalid_emails.append((index, email))
    
    print(f"✅ Valid emails: {valid_emails}")
    print(f"❌ Invalid emails: {len(invalid_emails)}")
    
    if invalid_emails:
        print("\nInvalid email addresses found:")
        for idx, email in invalid_emails[:10]:  # Show first 10
            print(f"  Row {idx}: {email}")

def check_github_profiles(csv_file: str) -> None:
    """Check if GitHub profiles are accessible"""
    print("🔍 Checking GitHub profile accessibility...")
    
    df = pd.read_csv(csv_file)
    accessible = 0
    inaccessible = []
    
    for index, row in df.iterrows():
        github_url = row.get('GitHub Profile', '')
        if github_url and 'github.com' in github_url:
            try:
                response = requests.head(github_url, timeout=5)
                if response.status_code == 200:
                    accessible += 1
                else:
                    inaccessible.append((index, github_url, response.status_code))
            except Exception as e:
                inaccessible.append((index, github_url, str(e)))
    
    print(f"✅ Accessible profiles: {accessible}")
    print(f"❌ Inaccessible profiles: {len(inaccessible)}")
    
    if inaccessible:
        print("\nInaccessible GitHub profiles:")
        for idx, url, error in inaccessible[:10]:  # Show first 10
            print(f"  Row {idx}: {url} - {error}")

def generate_statistics(csv_file: str) -> None:
    """Generate detailed statistics about the collected data"""
    print("📊 Generating statistics...")
    
    df = pd.read_csv(csv_file)
    
    print(f"\nDataset Overview:")
    print(f"Total records: {len(df)}")
    print(f"Columns: {list(df.columns)}")
    
    # Completion rates
    print(f"\nData Completion Rates:")
    for col in df.columns:
        if col != 'Date Collected':
            non_empty = df[col].notna().sum() - (df[col] == '').sum()
            percentage = (non_empty / len(df)) * 100
            print(f"  {col}: {non_empty}/{len(df)} ({percentage:.1f}%)")
    
    # Top affiliations
    affiliations = df['Affiliation'].dropna()
    affiliations = affiliations[affiliations != '']
    if len(affiliations) > 0:
        print(f"\nTop 10 Affiliations:")
        top_affiliations = affiliations.value_counts().head(10)
        for org, count in top_affiliations.items():
            print(f"  {org}: {count}")
    
    # Source distribution
    sources = df['Source Link'].dropna()
    source_domains = []
    for source in sources:
        if 'github.com' in source:
            source_domains.append('GitHub')
        elif 'fosdem.org' in source:
            source_domains.append('FOSDEM')
        elif 'pycon.org' in source:
            source_domains.append('PyCon')
        else:
            source_domains.append('Other Conference')
    
    if source_domains:
        print(f"\nSource Distribution:")
        from collections import Counter
        source_counts = Counter(source_domains)
        for source, count in source_counts.items():
            print(f"  {source}: {count}")

def export_filtered_data(csv_file: str, filters: Dict[str, str], output_file: str) -> None:
    """Export filtered subset of the data"""
    print(f"🔍 Applying filters and exporting to {output_file}...")
    
    df = pd.read_csv(csv_file)
    
    for column, value in filters.items():
        if column in df.columns:
            if value.startswith('contains:'):
                search_term = value.replace('contains:', '')
                df = df[df[column].str.contains(search_term, case=False, na=False)]
            elif value.startswith('not_empty'):
                df = df[df[column].notna() & (df[column] != '')]
    
    df.to_csv(output_file, index=False)
    print(f"✅ Exported {len(df)} filtered records to {output_file}")

def create_email_list(csv_file: str, output_file: str = 'speaker_emails.txt') -> None:
    """Create a simple text file with just email addresses"""
    print(f"📧 Creating email list: {output_file}")
    
    df = pd.read_csv(csv_file)
    emails = df['Email Address'].dropna()
    emails = emails[emails != '']
    
    with open(output_file, 'w') as f:
        for email in emails:
            f.write(f"{email}\n")
    
    print(f"✅ Created email list with {len(emails)} addresses")

def main():
    """Main utility function"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python utils.py <command> [csv_file]")
        print("Commands:")
        print("  validate_emails <csv_file>")
        print("  check_github <csv_file>")
        print("  stats <csv_file>")
        print("  emails <csv_file> [output_file]")
        return
    
    command = sys.argv[1]
    csv_file = sys.argv[2] if len(sys.argv) > 2 else 'speakers_database.csv'
    
    try:
        if command == 'validate_emails':
            validate_emails(csv_file)
        elif command == 'check_github':
            check_github_profiles(csv_file)
        elif command == 'stats':
            generate_statistics(csv_file)
        elif command == 'emails':
            output_file = sys.argv[3] if len(sys.argv) > 3 else 'speaker_emails.txt'
            create_email_list(csv_file, output_file)
        else:
            print(f"Unknown command: {command}")
    
    except FileNotFoundError:
        print(f"File not found: {csv_file}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
