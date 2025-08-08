#!/usr/bin/env python3
"""
Data Recovery Script for Speaker Collector

This script helps recover data that may have been lost due to crashes.
"""

import json
import pandas as pd
import os
from pathlib import Path
from datetime import datetime
import glob

def find_backup_files():
    """Find all backup files in the current directory"""
    backup_patterns = [
        "speakers_backup_*.json",
        "speakers_raw_*.csv",
        "speakers_interrupted_*.csv",
        "speakers_emergency_*.csv"
    ]
    
    found_files = []
    for pattern in backup_patterns:
        files = glob.glob(pattern)
        found_files.extend(files)
    
    return sorted(found_files, key=os.path.getmtime, reverse=True)

def recover_from_json_backup(backup_file):
    """Recover data from JSON backup file"""
    try:
        print(f"📂 Loading data from {backup_file}...")
        with open(backup_file, 'r') as f:
            data = json.load(f)
        
        # Convert to DataFrame
        df = pd.DataFrame(data)
        
        # Save as CSV
        output_file = f"speakers_recovered_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        df.to_csv(output_file, index=False)
        
        print(f"✅ Recovered {len(df)} speakers to {output_file}")
        return output_file
        
    except Exception as e:
        print(f"❌ Failed to recover from {backup_file}: {e}")
        return None

def clean_recovered_data(csv_file):
    """Clean up recovered data by removing invalid entries"""
    try:
        print(f"🧹 Cleaning data in {csv_file}...")
        df = pd.read_csv(csv_file)
        
        original_count = len(df)
        
        # Remove entries with None, empty, or invalid names
        df = df[df['Full Name'].notna()]
        df = df[df['Full Name'] != 'None']
        df = df[df['Full Name'] != '']
        df = df[df['Full Name'].str.len() >= 2]
        
        # Remove duplicates based on name
        df = df.drop_duplicates(subset=['Full Name'], keep='first')
        
        # Remove duplicates based on GitHub profile
        df = df.drop_duplicates(subset=['GitHub Profile'], keep='first')
        
        # Clean up the data
        df['Full Name'] = df['Full Name'].str.strip()
        df['Affiliation'] = df['Affiliation'].str.replace('@', '').str.strip()
        
        cleaned_count = len(df)
        
        # Save cleaned data
        cleaned_file = csv_file.replace('.csv', '_cleaned.csv')
        df.to_csv(cleaned_file, index=False)
        
        print(f"✅ Cleaned data: {original_count} → {cleaned_count} speakers")
        print(f"💾 Saved to: {cleaned_file}")
        
        return cleaned_file
        
    except Exception as e:
        print(f"❌ Failed to clean data: {e}")
        return None

def generate_recovery_stats(csv_file):
    """Generate statistics for recovered data"""
    try:
        df = pd.read_csv(csv_file)
        
        print(f"\n📊 Recovery Statistics for {csv_file}:")
        print("=" * 50)
        print(f"Total speakers: {len(df)}")
        
        # Completion rates
        for col in ['GitHub Profile', 'Email Address', 'Affiliation']:
            if col in df.columns:
                non_empty = df[col].notna().sum() - (df[col] == '').sum()
                percentage = (non_empty / len(df)) * 100
                print(f"{col}: {non_empty}/{len(df)} ({percentage:.1f}%)")
        
        # Top affiliations
        if 'Affiliation' in df.columns:
            affiliations = df['Affiliation'].dropna()
            affiliations = affiliations[affiliations != '']
            if len(affiliations) > 0:
                print(f"\nTop 5 Affiliations:")
                top_affiliations = affiliations.value_counts().head(5)
                for org, count in top_affiliations.items():
                    print(f"  {org}: {count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to generate stats: {e}")
        return False

def main():
    """Main recovery function"""
    print("🔧 Speaker Collector Data Recovery Tool\n")
    
    # Find backup files
    backup_files = find_backup_files()
    
    if not backup_files:
        print("❌ No backup files found in current directory")
        print("Looking for patterns: speakers_backup_*.json, speakers_raw_*.csv, etc.")
        return
    
    print(f"📁 Found {len(backup_files)} backup files:")
    for i, file in enumerate(backup_files):
        file_size = os.path.getsize(file)
        file_time = datetime.fromtimestamp(os.path.getmtime(file))
        print(f"  {i+1}. {file} ({file_size:,} bytes, {file_time.strftime('%Y-%m-%d %H:%M:%S')})")
    
    # Process each backup file
    recovered_files = []
    
    for backup_file in backup_files:
        if backup_file.endswith('.json'):
            recovered_file = recover_from_json_backup(backup_file)
            if recovered_file:
                recovered_files.append(recovered_file)
        elif backup_file.endswith('.csv'):
            # CSV files are already in the right format, just clean them
            cleaned_file = clean_recovered_data(backup_file)
            if cleaned_file:
                recovered_files.append(cleaned_file)
    
    if recovered_files:
        print(f"\n🎉 Recovery completed! {len(recovered_files)} files recovered:")
        for file in recovered_files:
            print(f"  📄 {file}")
            generate_recovery_stats(file)
    else:
        print("\n❌ No data could be recovered")

if __name__ == "__main__":
    main()
