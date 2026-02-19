import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  ActivityIndicator,
  Alert,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../../utils/AuthContext';
import { COLORS } from '../../constants/config';

export default function RegisterScreen({ navigation }) {
  const { register } = useAuth();
  const [role, setRole] = useState('customer');
  const [loading, setLoading] = useState(false);
  
  const [customerForm, setCustomerForm] = useState({
    email: '',
    password: '',
    full_name: '',
    phone_number: '',
  });

  const [businessForm, setBusinessForm] = useState({
    email: '',
    password: '',
    owner_name: '',
    business_name: '',
    business_type: '',
  });

  const handleRegister = async () => {
    const formData = role === 'customer' ? customerForm : businessForm;
    
    if (!formData.email || !formData.password) {
      Alert.alert('Error', 'Please fill in all required fields');
      return;
    }

    setLoading(true);
    try {
      await register(formData, role);
      Alert.alert('Success', 'Account created successfully!');
    } catch (error) {
      Alert.alert('Registration Failed', error.response?.data?.detail || 'Something went wrong');
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.keyboardView}
      >
        <ScrollView contentContainerStyle={styles.scrollContent}>
          <View style={styles.header}>
            <Text style={styles.logo}>🐕 DogtyDraw</Text>
            <Text style={styles.subtitle}>Create your account</Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.label}>I am a</Text>
            <View style={styles.roleContainer}>
              {['customer', 'business'].map((r) => (
                <TouchableOpacity
                  key={r}
                  style={[
                    styles.roleButton,
                    role === r && styles.roleButtonActive,
                  ]}
                  onPress={() => setRole(r)}
                >
                  <Text
                    style={[
                      styles.roleText,
                      role === r && styles.roleTextActive,
                    ]}
                  >
                    {r.charAt(0).toUpperCase() + r.slice(1)}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            {role === 'customer' ? (
              <>
                <Text style={styles.label}>Full Name *</Text>
                <TextInput
                  style={styles.input}
                  value={customerForm.full_name}
                  onChangeText={(text) => setCustomerForm({ ...customerForm, full_name: text })}
                  placeholder="John Doe"
                />

                <Text style={styles.label}>Email *</Text>
                <TextInput
                  style={styles.input}
                  value={customerForm.email}
                  onChangeText={(text) => setCustomerForm({ ...customerForm, email: text })}
                  placeholder="your@email.com"
                  keyboardType="email-address"
                  autoCapitalize="none"
                />

                <Text style={styles.label}>Phone Number</Text>
                <TextInput
                  style={styles.input}
                  value={customerForm.phone_number}
                  onChangeText={(text) => setCustomerForm({ ...customerForm, phone_number: text })}
                  placeholder="+1234567890"
                  keyboardType="phone-pad"
                />

                <Text style={styles.label}>Password *</Text>
                <TextInput
                  style={styles.input}
                  value={customerForm.password}
                  onChangeText={(text) => setCustomerForm({ ...customerForm, password: text })}
                  placeholder="Create password"
                  secureTextEntry
                />
              </>
            ) : (
              <>
                <Text style={styles.label}>Owner Name *</Text>
                <TextInput
                  style={styles.input}
                  value={businessForm.owner_name}
                  onChangeText={(text) => setBusinessForm({ ...businessForm, owner_name: text })}
                  placeholder="John Smith"
                />

                <Text style={styles.label}>Business Name *</Text>
                <TextInput
                  style={styles.input}
                  value={businessForm.business_name}
                  onChangeText={(text) => setBusinessForm({ ...businessForm, business_name: text })}
                  placeholder="My Business"
                />

                <Text style={styles.label}>Business Type *</Text>
                <TextInput
                  style={styles.input}
                  value={businessForm.business_type}
                  onChangeText={(text) => setBusinessForm({ ...businessForm, business_type: text })}
                  placeholder="Restaurant, Retail, etc."
                />

                <Text style={styles.label}>Email *</Text>
                <TextInput
                  style={styles.input}
                  value={businessForm.email}
                  onChangeText={(text) => setBusinessForm({ ...businessForm, email: text })}
                  placeholder="business@email.com"
                  keyboardType="email-address"
                  autoCapitalize="none"
                />

                <Text style={styles.label}>Password *</Text>
                <TextInput
                  style={styles.input}
                  value={businessForm.password}
                  onChangeText={(text) => setBusinessForm({ ...businessForm, password: text })}
                  placeholder="Create password"
                  secureTextEntry
                />
              </>
            )}

            <TouchableOpacity
              style={[styles.button, loading && styles.buttonDisabled]}
              onPress={handleRegister}
              disabled={loading}
            >
              {loading ? (
                <ActivityIndicator color="#fff" />
              ) : (
                <Text style={styles.buttonText}>Create Account</Text>
              )}
            </TouchableOpacity>

            <TouchableOpacity
              style={styles.linkButton}
              onPress={() => navigation.navigate('Login')}
            >
              <Text style={styles.linkText}>
                Already have an account? <Text style={styles.linkTextBold}>Sign In</Text>
              </Text>
            </TouchableOpacity>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
  },
  keyboardView: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    paddingHorizontal: 24,
    paddingTop: 40,
    paddingBottom: 24,
  },
  header: {
    alignItems: 'center',
    marginBottom: 40,
  },
  logo: {
    fontSize: 40,
    fontWeight: 'bold',
    color: COLORS.primary,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 18,
    color: COLORS.textLight,
  },
  form: {
    flex: 1,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.text,
    marginBottom: 8,
    marginTop: 16,
  },
  roleContainer: {
    flexDirection: 'row',
    gap: 8,
    marginBottom: 8,
  },
  roleButton: {
    flex: 1,
    paddingVertical: 12,
    borderRadius: 8,
    borderWidth: 2,
    borderColor: COLORS.border,
    alignItems: 'center',
  },
  roleButtonActive: {
    borderColor: COLORS.primary,
    backgroundColor: COLORS.primary,
  },
  roleText: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.text,
  },
  roleTextActive: {
    color: '#fff',
  },
  input: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 12,
    fontSize: 16,
    marginBottom: 8,
  },
  button: {
    backgroundColor: COLORS.primary,
    borderRadius: 8,
    paddingVertical: 16,
    alignItems: 'center',
    marginTop: 24,
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  buttonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  linkButton: {
    marginTop: 16,
    alignItems: 'center',
  },
  linkText: {
    fontSize: 14,
    color: COLORS.textLight,
  },
  linkTextBold: {
    color: COLORS.primary,
    fontWeight: '600',
  },
});
