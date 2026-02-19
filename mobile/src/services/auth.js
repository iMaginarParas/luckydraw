import api from './api';
import AsyncStorage from '@react-native-async-storage/async-storage';

export const authService = {
  async login(email, password, role) {
    const response = await api.post('/auth/login', { email, password, role });
    const { token, user } = response.data;
    
    await AsyncStorage.setItem('token', token);
    await AsyncStorage.setItem('user', JSON.stringify(user));
    await AsyncStorage.setItem('role', role);
    
    return { token, user, role };
  },

  async registerCustomer(data) {
    const response = await api.post('/auth/customer/register', data);
    const { token, user } = response.data;
    
    await AsyncStorage.setItem('token', token);
    await AsyncStorage.setItem('user', JSON.stringify(user));
    await AsyncStorage.setItem('role', 'customer');
    
    return { token, user, role: 'customer' };
  },

  async registerBusiness(data) {
    const response = await api.post('/auth/business/register', data);
    const { token, user } = response.data;
    
    await AsyncStorage.setItem('token', token);
    await AsyncStorage.setItem('user', JSON.stringify(user));
    await AsyncStorage.setItem('role', 'business');
    
    return { token, user, role: 'business' };
  },

  async logout() {
    await AsyncStorage.multiRemove(['token', 'user', 'role']);
  },

  async getCurrentUser() {
    const token = await AsyncStorage.getItem('token');
    if (!token) return null;
    
    const user = await AsyncStorage.getItem('user');
    const role = await AsyncStorage.getItem('role');
    
    return {
      user: user ? JSON.parse(user) : null,
      role,
      token,
    };
  },
};
