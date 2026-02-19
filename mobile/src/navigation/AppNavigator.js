import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../utils/AuthContext';
import { COLORS } from '../constants/config';

// Auth Screens
import LoginScreen from '../screens/auth/LoginScreen';
import RegisterScreen from '../screens/auth/RegisterScreen';

// Customer Screens
import CustomerEventsScreen from '../screens/customer/CustomerEventsScreen';
import JoinedBusinessesScreen from '../screens/customer/JoinedBusinessesScreen';
import JoinedEventsScreen from '../screens/customer/JoinedEventsScreen';

// Business Screens
import BusinessDashboardScreen from '../screens/business/BusinessDashboardScreen';
import BusinessProfileScreen from '../screens/business/BusinessProfileScreen';

// Admin Screens
import AdminDashboardScreen from '../screens/admin/AdminDashboardScreen';

const Stack = createNativeStackNavigator();
const Tab = createBottomTabNavigator();

const CustomerTabs = () => (
  <Tab.Navigator
    screenOptions={{
      tabBarActiveTintColor: COLORS.primary,
      tabBarInactiveTintColor: COLORS.textLight,
      headerShown: false,
    }}
  >
    <Tab.Screen
      name="Discover"
      component={CustomerEventsScreen}
      options={{
        tabBarIcon: ({ color, size }) => (
          <Ionicons name="search" size={size} color={color} />
        ),
      }}
    />
    <Tab.Screen
      name="Businesses"
      component={JoinedBusinessesScreen}
      options={{
        tabBarIcon: ({ color, size }) => (
          <Ionicons name="business" size={size} color={color} />
        ),
      }}
    />
    <Tab.Screen
      name="My Events"
      component={JoinedEventsScreen}
      options={{
        tabBarIcon: ({ color, size }) => (
          <Ionicons name="calendar" size={size} color={color} />
        ),
      }}
    />
  </Tab.Navigator>
);

const BusinessTabs = () => (
  <Tab.Navigator
    screenOptions={{
      tabBarActiveTintColor: COLORS.primary,
      tabBarInactiveTintColor: COLORS.textLight,
      headerShown: false,
    }}
  >
    <Tab.Screen
      name="Dashboard"
      component={BusinessDashboardScreen}
      options={{
        tabBarIcon: ({ color, size }) => (
          <Ionicons name="grid" size={size} color={color} />
        ),
      }}
    />
    <Tab.Screen
      name="Profile"
      component={BusinessProfileScreen}
      options={{
        tabBarIcon: ({ color, size }) => (
          <Ionicons name="person" size={size} color={color} />
        ),
      }}
    />
  </Tab.Navigator>
);

const AdminTabs = () => (
  <Tab.Navigator
    screenOptions={{
      tabBarActiveTintColor: COLORS.primary,
      tabBarInactiveTintColor: COLORS.textLight,
      headerShown: false,
    }}
  >
    <Tab.Screen
      name="Dashboard"
      component={AdminDashboardScreen}
      options={{
        tabBarIcon: ({ color, size }) => (
          <Ionicons name="stats-chart" size={size} color={color} />
        ),
      }}
    />
  </Tab.Navigator>
);

export default function AppNavigator() {
  const { user, role, loading } = useAuth();

  if (loading) {
    return null; // Or loading screen
  }

  return (
    <NavigationContainer>
      <Stack.Navigator screenOptions={{ headerShown: false }}>
        {!user ? (
          <>
            <Stack.Screen name="Login" component={LoginScreen} />
            <Stack.Screen name="Register" component={RegisterScreen} />
          </>
        ) : role === 'customer' ? (
          <Stack.Screen name="CustomerApp" component={CustomerTabs} />
        ) : role === 'business' ? (
          <Stack.Screen name="BusinessApp" component={BusinessTabs} />
        ) : role === 'admin' ? (
          <Stack.Screen name="AdminApp" component={AdminTabs} />
        ) : null}
      </Stack.Navigator>
    </NavigationContainer>
  );
}
