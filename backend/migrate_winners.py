#!/usr/bin/env python3
"""
Migration script to create winners records for events where draw was executed
but winners collection entry is missing.

This fixes events that were executed with the old broken code before the fix.
"""

from pymongo import MongoClient
from datetime import datetime

def migrate_missing_winners():
    client = MongoClient('mongodb://localhost:27017')
    db = client['test_database']
    
    # Find all events that have draw_executed_at but no winners record
    events_with_draw = db.events.find({
        'draw_executed_at': {'$exists': True, '$ne': None}
    }, {'_id': 0, 'event_id': 1, 'event_name': 1, 'draw_executed_at': 1, 'prizes': 1})
    
    migrated_count = 0
    skipped_count = 0
    
    for event in events_with_draw:
        event_id = event['event_id']
        
        # Check if winners record already exists
        existing_winners = db.winners.find_one({'event_id': event_id})
        if existing_winners:
            print(f"⏭️  Skipping {event_id} - winners record already exists")
            skipped_count += 1
            continue
        
        # Get winner coupons
        winner_coupons = list(db.coupons.find(
            {'event_id': event_id, 'status': 'winner'},
            {'_id': 0}
        ).sort('created_at', 1))
        
        if not winner_coupons:
            print(f"⚠️  Event {event_id} has draw_executed_at but no winner coupons")
            continue
        
        # Build winners array
        winners = []
        prizes = event.get('prizes', [])
        
        for idx, coupon in enumerate(winner_coupons):
            if idx < len(prizes):
                prize = prizes[idx]
            else:
                prize = prizes[-1] if prizes else {
                    'prize_name': 'Prize',
                    'prize_amount': '0',
                    'prize_description': ''
                }
            
            # Create prize name if empty
            prize_name = prize.get('prize_name') or f"Prize #{idx + 1}"
            
            winner = {
                'prize_name': prize_name,
                'prize_amount': prize.get('prize_amount', 0),
                'prize_description': prize.get('prize_description', ''),
                'coupon_id': coupon.get('coupon_id'),
                'user_id': coupon.get('user_id')
            }
            winners.append(winner)
        
        # Get total coupons count
        total_coupons = db.coupons.count_documents({'event_id': event_id})
        
        # Create winners document
        winners_doc = {
            'event_id': event_id,
            'winners': winners,
            'total_coupons': total_coupons,
            'rng_hash': 'migrated-from-legacy-draw',
            'executed_at': event.get('draw_executed_at')
        }
        
        # Insert into winners collection
        db.winners.insert_one(winners_doc)
        
        print(f"✅ Migrated {event_id} ({event.get('event_name')})")
        print(f"   Winners: {len(winners)}, Total coupons: {total_coupons}")
        migrated_count += 1
    
    client.close()
    
    print(f"\n📊 Migration Summary:")
    print(f"   Migrated: {migrated_count}")
    print(f"   Skipped (already existed): {skipped_count}")
    print(f"   Total processed: {migrated_count + skipped_count}")

if __name__ == '__main__':
    print("🔄 Starting winners migration...\n")
    migrate_missing_winners()
    print("\n✅ Migration complete!")
