import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  ActivityIndicator,
  RefreshControl,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import api from '../../services/api';
import { COLORS } from '../../constants/config';

export default function JoinedBusinessesScreen() {
  const [businesses, setBusinesses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchJoinedBusinesses();
  }, []);

  const fetchJoinedBusinesses = async () => {
    try {
      const response = await api.get('/customers/my-businesses');
      setBusinesses(response.data);
    } catch (error) {
      Alert.alert('Error', 'Failed to load businesses');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const renderBusinessCard = ({ item: business }) => (
    <View style={styles.card}>
      <Text style={styles.businessName}>{business.business_name}</Text>
      <Text style={styles.businessType}>{business.business_type}</Text>
      
      {business.business_description && (
        <Text style={styles.description} numberOfLines={2}>
          {business.business_description}
        </Text>
      )}

      <View style={styles.statusContainer}>
        {business.membership_status === 'approved' ? (
          <View style={[styles.statusBadge, { backgroundColor: '#dcfce7' }]}>
            <Ionicons name="checkmark-circle" size={16} color="#16a34a" />
            <Text style={{ color: '#16a34a', marginLeft: 6, fontWeight: '600' }}>Member</Text>
          </View>
        ) : (
          <View style={[styles.statusBadge, { backgroundColor: '#fef3c7' }]}>
            <Ionicons name="time" size={16} color="#d97706" />
            <Text style={{ color: '#d97706', marginLeft: 6, fontWeight: '600' }}>Pending Approval</Text>
          </View>
        )}
      </View>
    </View>
  );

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
        <Text style={styles.title}>My Businesses</Text>
        <Text style={styles.subtitle}>Businesses you've joined</Text>
      </View>

      <FlatList
        data={businesses}
        renderItem={renderBusinessCard}
        keyExtractor={(item) => item.business_id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); fetchJoinedBusinesses(); }} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="business-outline" size={64} color={COLORS.textLight} />
            <Text style={styles.emptyText}>You haven't joined any businesses yet</Text>
            <Text style={styles.emptySubtext}>Discover events to join businesses</Text>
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
  businessName: {
    fontSize: 18,
    fontWeight: 'bold',
    color: COLORS.primary,
    marginBottom: 4,
  },
  businessType: {
    fontSize: 14,
    color: COLORS.textLight,
    marginBottom: 8,
  },
  description: {
    fontSize: 14,
    color: COLORS.text,
    marginBottom: 12,
  },
  statusContainer: {
    marginTop: 8,
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 8,
    alignSelf: 'flex-start',
  },
  emptyContainer: {
    alignItems: 'center',
    paddingVertical: 60,
  },
  emptyText: {
    fontSize: 16,
    color: COLORS.text,
    marginTop: 16,
    fontWeight: '600',
  },
  emptySubtext: {
    fontSize: 14,
    color: COLORS.textLight,
    marginTop: 4,
  },
});
