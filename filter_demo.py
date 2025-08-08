#!/usr/bin/env python3
"""
Demo script showing speaker filtering capabilities
"""

import pandas as pd
from speaker_filter import SpeakerFilter
import os

def demo_basic_filtering():
    """Demo basic filtering functionality"""
    print("🎯 Speaker Filter Demo\n")
    
    # Check if the speaker database exists
    db_file = "speakers_database_20250626_204802.csv"
    if not os.path.exists(db_file):
        print(f"❌ Database file {db_file} not found")
        print("Please run the speaker collector first or specify a different file")
        return
    
    # Load the data
    print(f"📂 Loading speaker database: {db_file}")
    df = pd.read_csv(db_file)
    print(f"✅ Loaded {len(df)} speakers\n")
    
    # Initialize filter
    filter_tool = SpeakerFilter()
    
    # Demo 1: Filter by contribution count
    print("🔍 Demo 1: Top Contributors (100+ contributions)")
    print("=" * 50)
    high_contributors = filter_tool.filter_by_contribution_count(df.copy(), min_contributions=100)
    
    if len(high_contributors) > 0:
        print(f"Found {len(high_contributors)} speakers with 100+ contributions:")
        top_5 = high_contributors.nlargest(5, 'contribution_count')[['Full Name', 'contribution_count', 'Project/Contribution']]
        for _, speaker in top_5.iterrows():
            print(f"  • {speaker['Full Name']}: {speaker['contribution_count']} contributions")
        
        # Save filtered results
        high_contributors.to_csv("high_contributors_demo.csv", index=False)
        print(f"💾 Saved to: high_contributors_demo.csv\n")
    else:
        print("No speakers found with 100+ contributions\n")
    
    # Demo 2: Filter by project keywords
    print("🔍 Demo 2: AI/ML Experts")
    print("=" * 50)
    ai_keywords = ['tensorflow', 'pytorch', 'machine-learning', 'artificial-intelligence', 'neural', 'deep-learning']
    ai_experts = filter_tool.filter_by_project_keywords(df.copy(), ai_keywords)
    
    if len(ai_experts) > 0:
        print(f"Found {len(ai_experts)} AI/ML experts:")
        for _, speaker in ai_experts.head(5).iterrows():
            print(f"  • {speaker['Full Name']}: {speaker['Project/Contribution'][:60]}...")
        
        ai_experts.to_csv("ai_experts_demo.csv", index=False)
        print(f"💾 Saved to: ai_experts_demo.csv\n")
    else:
        print("No AI/ML experts found\n")
    
    # Demo 3: Filter by company
    print("🔍 Demo 3: Big Tech Company Contributors")
    print("=" * 50)
    big_tech = ['Google', 'Microsoft', 'Meta', 'Apple', 'Amazon', 'Netflix', 'Tesla']
    tech_speakers = filter_tool.filter_by_company(df.copy(), big_tech)
    
    if len(tech_speakers) > 0:
        print(f"Found {len(tech_speakers)} speakers from major tech companies:")
        for _, speaker in tech_speakers.head(5).iterrows():
            print(f"  • {speaker['Full Name']} ({speaker['Affiliation']})")
        
        tech_speakers.to_csv("big_tech_speakers_demo.csv", index=False)
        print(f"💾 Saved to: big_tech_speakers_demo.csv\n")
    else:
        print("No speakers from major tech companies found\n")
    
    # Demo 4: Top contributors
    print("🔍 Demo 4: Top 10 Contributors Overall")
    print("=" * 50)
    top_contributors = filter_tool.filter_top_contributors(df.copy(), top_n=10)
    
    if len(top_contributors) > 0:
        print("Top 10 contributors by contribution count:")
        for i, (_, speaker) in enumerate(top_contributors.iterrows(), 1):
            contributions = speaker.get('contribution_count', 0)
            print(f"  {i:2d}. {speaker['Full Name']}: {contributions} contributions")
        
        top_contributors.to_csv("top_10_contributors_demo.csv", index=False)
        print(f"💾 Saved to: top_10_contributors_demo.csv\n")
    
    print("🎉 Demo completed! Check the generated CSV files for filtered results.")

def demo_advanced_filtering():
    """Demo advanced filtering with GitHub API"""
    print("🔍 Advanced Demo: GitHub Activity Analysis")
    print("=" * 50)
    print("⚠️  Note: This requires GitHub API calls and may take time due to rate limiting")
    
    response = input("Continue with advanced demo? (y/N): ")
    if response.lower() != 'y':
        return
    
    db_file = "speakers_database_20250626_204802.csv"
    if not os.path.exists(db_file):
        print(f"❌ Database file {db_file} not found")
        return
    
    df = pd.read_csv(db_file)
    filter_tool = SpeakerFilter()
    
    # Take a small sample for demo
    sample_df = df.head(10)
    print(f"📊 Analyzing GitHub activity for {len(sample_df)} speakers (sample)...")
    
    # Filter by GitHub activity
    active_speakers = filter_tool.filter_by_github_activity(
        sample_df, 
        min_repos=5, 
        min_followers=10
    )
    
    if len(active_speakers) > 0:
        active_speakers.to_csv("github_active_demo.csv", index=False)
        print(f"💾 Saved GitHub-active speakers to: github_active_demo.csv")
    
    print("🎉 Advanced demo completed!")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'advanced':
        demo_advanced_filtering()
    else:
        demo_basic_filtering()
        
        print("\n💡 Want to try advanced filtering with GitHub API analysis?")
        print("   Run: python filter_demo.py advanced")
        print("\n📚 For more filtering options, use:")
        print("   python cli.py filter --help")
