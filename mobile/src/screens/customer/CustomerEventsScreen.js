import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import api from '../../services/api';
import { useAuth } from '../../utils/AuthContext';
import { COLORS } from '../../constants/config';

export default function CustomerEventsScreen() {
  const { logout } = useAuth();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [joining, setJoining] = useState(null);

  useEffect(() => {
    fetchEvents();
  }, []);

  const fetchEvents = async () => {
    try {
      const response = await api.get('/events/active');
      setEvents(response.data);
    } catch (error) {
      Alert.alert('Error', 'Failed to load events');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleJoinEvent = async (eventId) => {
    setJoining(eventId);
    try {
      await api.post(`/events/join?event_id=${eventId}`);
      Alert.alert('Success', 'Join request sent!');
      fetchEvents();
    } catch (error) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to join event');
    } finally {
      setJoining(null);
    }
  };

  const renderEventCard = ({ item: event }) => {
    const isExpired = (() => {
      const eventEndDate = new Date(event.end_date);
      const gracePeriodDate = new Date(eventEndDate.getTime() + 24 * 60 * 60 * 1000);
      return gracePeriodDate < new Date();
    })();

    const membershipStatus = event.membership_status || 'not_joined';

    return (
      <View style={styles.card}>
        <View style={styles.cardHeader}>
          <Text style={styles.eventName}>{event.event_name}</Text>
          <View style={[styles.badge, styles.badgeActive]}>
            <Text style={styles.badgeText}>{event.status}</Text>
          </View>
        </View>

        <Text style={styles.businessName}>{event.business_name}</Text>
        <Text style={styles.eventDescription} numberOfLines={2}>
          {event.event_description}
        </Text>

        <View style={styles.infoRow}>
          <Ionicons name="calendar" size={14} color={COLORS.textLight} />
          <Text style={styles.infoText}>
            {new Date(event.start_date).toLocaleDateString()} - {new Date(event.end_date).toLocaleDateString()}
          </Text>
        </View>

        <View style={styles.infoRow}>
          <Ionicons name="pricetag" size={14} color={COLORS.textLight} />
          <Text style={styles.infoText}>Coupon: ${event.coupon_value}</Text>
        </View>

        {membershipStatus === 'approved' ? (
          <View style={[styles.statusBadge, { backgroundColor: '#dcfce7' }]}>
            <Ionicons name="checkmark-circle" size={16} color="#16a34a" />
            <Text style={{ color: '#16a34a', marginLeft: 6, fontWeight: '600' }}>Already Joined</Text>
          </View>
        ) : membershipStatus === 'pending' ? (
          <View style={[styles.statusBadge, { backgroundColor: '#fef3c7' }]}>
            <Ionicons name="time" size={16} color="#d97706" />
            <Text style={{ color: '#d97706', marginLeft: 6, fontWeight: '600' }}>Pending Approval</Text>
          </View>
        ) : isExpired ? (
          <View style={[styles.statusBadge, { backgroundColor: '#fee2e2' }]}>
            <Text style={{ color: '#dc2626', fontWeight: '600' }}>Event Expired</Text>
          </View>
        ) : (
          <TouchableOpacity
            style={[styles.joinButton, joining === event.event_id && styles.buttonDisabled]}
            onPress={() => handleJoinEvent(event.event_id)}
            disabled={joining === event.event_id}
          >
            {joining === event.event_id ? (
              <ActivityIndicator color="#fff" size="small" />
            ) : (
              <Text style={styles.joinButtonText}>Join Event</Text>
            )}
          </TouchableOpacity>
        )}
      </View>
    );
  };

  if (loading) {
    return (
      <View style={styles.centerContainer}>
        <ActivityIndicator size="large" color={COLORS.primary} />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <View>
          <Text style={styles.title}>Discover Events</Text>
          <Text style={styles.subtitle}>Join events and win prizes!</Text>
        </View>
        <TouchableOpacity onPress={logout}>
          <Ionicons name="log-out-outline" size={24} color={COLORS.primary} />
        </TouchableOpacity>
      </View>

      <FlatList
        data={events}
        renderItem={renderEventCard}
        keyExtractor={(item) => item.event_id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); fetchEvents(); }} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="calendar-outline" size={64} color={COLORS.textLight} />
            <Text style={styles.emptyText}>No active events available</Text>
          </View>
        }
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f9fafb',
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 16,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    color: COLORS.primary,
  },
  subtitle: {
    fontSize: 14,
    color: COLORS.textLight,
  },
  listContent: {
    padding: 16,
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 8,
  },
  eventName: {
    fontSize: 18,
    fontWeight: 'bold',
    color: COLORS.primary,
    flex: 1,
    marginRight: 8,
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  badgeActive: {
    backgroundColor: '#dcfce7',
  },
  badgeText: {
    fontSize: 12,
    color: '#16a34a',
    fontWeight: '600',
  },
  businessName: {
    fontSize: 14,
    color: COLORS.textLight,
    marginBottom: 8,
  },
  eventDescription: {
    fontSize: 14,
    color: COLORS.text,
    marginBottom: 12,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 6,
  },
  infoText: {
    fontSize: 13,
    color: COLORS.textLight,
    marginLeft: 6,
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: 8,
    marginTop: 12,
  },
  joinButton: {
    backgroundColor: COLORS.primary,
    borderRadius: 8,
    paddingVertical: 12,
    alignItems: 'center',
    marginTop: 12,
  },
  joinButtonText: {
    color: '#fff',
    fontSize: 15,
    fontWeight: '600',
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  emptyContainer: {
    alignItems: 'center',
    paddingVertical: 60,
  },
  emptyText: {
    fontSize: 16,
    color: COLORS.textLight,
    marginTop: 16,
  },
});
