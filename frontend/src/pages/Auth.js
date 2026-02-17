import { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import axios from 'axios';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Auth({ onAuthSuccess }) {
  const navigate = useNavigate();
  const location = useLocation();
  const isRegister = location.pathname === '/register';
  const [activeTab, setActiveTab] = useState('customer');
  const [loading, setLoading] = useState(false);
  
  // Country codes for phone numbers
  const countryCodes = [
    { code: '+1', country: 'US', flag: '🇺🇸' },
    { code: '+44', country: 'UK', flag: '🇬🇧' },
    { code: '+91', country: 'IN', flag: '🇮🇳' },
    { code: '+86', country: 'CN', flag: '🇨🇳' },
    { code: '+81', country: 'JP', flag: '🇯🇵' },
    { code: '+49', country: 'DE', flag: '🇩🇪' },
    { code: '+33', country: 'FR', flag: '🇫🇷' },
    { code: '+61', country: 'AU', flag: '🇦🇺' },
    { code: '+55', country: 'BR', flag: '🇧🇷' },
    { code: '+52', country: 'MX', flag: '🇲🇽' },
    { code: '+82', country: 'KR', flag: '🇰🇷' },
    { code: '+39', country: 'IT', flag: '🇮🇹' },
    { code: '+34', country: 'ES', flag: '🇪🇸' },
    { code: '+7', country: 'RU', flag: '🇷🇺' },
    { code: '+971', country: 'AE', flag: '🇦🇪' },
    { code: '+65', country: 'SG', flag: '🇸🇬' },
    { code: '+27', country: 'ZA', flag: '🇿🇦' },
    { code: '+20', country: 'EG', flag: '🇪🇬' },
    { code: '+234', country: 'NG', flag: '🇳🇬' },
  ];
  
  const [customerCountryCode, setCustomerCountryCode] = useState('+1');
  const [businessCountryCode, setBusinessCountryCode] = useState('+1');
  
  const [customerForm, setCustomerForm] = useState({
    email: '',
    password: '',
    full_name: '',
    phone_number: '',
    address: ''
  });

  const [businessForm, setBusinessForm] = useState({
    email: '',
    password: '',
    owner_name: '',
    business_name: '',
    business_type: '',
    business_description: '',
    address: '',
    phone_number: ''
  });

  const [adminForm, setAdminForm] = useState({
    email: '',
    password: ''
  });

  const handleCustomerSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (isRegister) {
        // Combine country code with phone number
        const formData = {
          ...customerForm,
          phone_number: `${customerCountryCode}${customerForm.phone_number}`
        };
        
        const response = await axios.post(`${API}/auth/customer/register`, formData);
        localStorage.setItem('token', response.data.token);
        localStorage.setItem('user', JSON.stringify(response.data.user));
        localStorage.setItem('role', 'customer');
        toast.success('Account created!');
        onAuthSuccess(response.data.user, 'customer');
        
        // Check for return URL
        const returnUrl = localStorage.getItem('returnUrl');
        setTimeout(() => {
          if (returnUrl) {
            localStorage.removeItem('returnUrl');
            navigate(returnUrl);
          } else {
            navigate('/customer/events');
          }
        }, 100);
      } else {
        // Direct login without verification code
        const response = await axios.post(`${API}/auth/login`, {
          email: customerForm.email,
          password: customerForm.password,
          role: 'customer'
        });
        
        // Store authentication data
        localStorage.setItem('token', response.data.token);
        localStorage.setItem('user', JSON.stringify(response.data.user));
        localStorage.setItem('role', 'customer');
        
        toast.success('Login successful!');
        onAuthSuccess(response.data.user, 'customer');
        
        // Check for return URL
        const returnUrl = localStorage.getItem('returnUrl');
        setTimeout(() => {
          if (returnUrl) {
            localStorage.removeItem('returnUrl');
            navigate(returnUrl);
          } else {
            navigate('/customer/events');
          }
        }, 100);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const handleBusinessSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (isRegister) {
        // Combine country code with phone number
        const formData = {
          ...businessForm,
          phone_number: businessForm.phone_number 
            ? `${businessCountryCode}${businessForm.phone_number}` 
            : undefined
        };
        
        const response = await axios.post(`${API}/auth/business/register`, formData);
        localStorage.setItem('token', response.data.token);
        localStorage.setItem('user', JSON.stringify(response.data.user));
        localStorage.setItem('role', 'business');
        toast.success('Account created!');
        onAuthSuccess(response.data.user, 'business');
        // Use setTimeout to ensure state update completes before navigation
        setTimeout(() => {
          navigate('/business/dashboard');
        }, 100);
      } else {
        // Direct login without verification code
        const response = await axios.post(`${API}/auth/login`, {
          email: businessForm.email,
          password: businessForm.password,
          role: 'business'
        });
        
        // Store authentication data
        localStorage.setItem('token', response.data.token);
        localStorage.setItem('user', JSON.stringify(response.data.user));
        localStorage.setItem('role', 'business');
        
        toast.success('Login successful!');
        onAuthSuccess(response.data.user, 'business');
        // Use setTimeout to ensure state update completes before navigation
        setTimeout(() => {
          navigate('/business/dashboard');
        }, 100);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const handleAdminSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      // Direct login without verification code
      const response = await axios.post(`${API}/auth/login`, {
        email: adminForm.email,
        password: adminForm.password,
        role: 'admin'
      });
      
      // Store authentication data
      localStorage.setItem('token', response.data.token);
      localStorage.setItem('user', JSON.stringify(response.data.user));
      localStorage.setItem('role', 'admin');
      
      toast.success('Login successful!');
      onAuthSuccess(response.data.user, 'admin');
      // Use setTimeout to ensure state update completes before navigation
      setTimeout(() => {
        navigate('/admin/dashboard');
      }, 100);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-cream flex items-center justify-center p-4" data-testid="auth-page">
      <Card className="w-full max-w-2xl p-8">
        <h2 className="font-playfair font-bold text-3xl text-center text-primary mb-6" data-testid="auth-title">
          {isRegister ? 'Create Account' : 'Login'}
        </h2>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-3 mb-8">
            <TabsTrigger value="customer" data-testid="customer-tab">Customer</TabsTrigger>
            <TabsTrigger value="business" data-testid="business-tab">Business</TabsTrigger>
            {!isRegister && <TabsTrigger value="admin" data-testid="admin-tab">Admin</TabsTrigger>}
          </TabsList>

          <TabsContent value="customer">
            <form onSubmit={handleCustomerSubmit} className="space-y-4">
              {isRegister && (
                <>
                  <div>
                    <Label>Full Name</Label>
                    <Input
                      value={customerForm.full_name}
                      onChange={(e) => setCustomerForm({ ...customerForm, full_name: e.target.value })}
                      required
                      data-testid="customer-name-input"
                    />
                  </div>
                  <div>
                    <Label>Phone Number</Label>
                    <div className="flex gap-2">
                      <select
                        value={customerCountryCode}
                        onChange={(e) => setCustomerCountryCode(e.target.value)}
                        className="w-32 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
                        data-testid="customer-country-code"
                      >
                        {countryCodes.map((country) => (
                          <option key={country.code} value={country.code}>
                            {country.flag} {country.code}
                          </option>
                        ))}
                      </select>
                      <Input
                        type="tel"
                        value={customerForm.phone_number}
                        onChange={(e) => setCustomerForm({ ...customerForm, phone_number: e.target.value.replace(/[^0-9]/g, '') })}
                        placeholder="1234567890"
                        required
                        data-testid="customer-phone-input"
                        className="flex-1"
                      />
                    </div>
                  </div>
                </>
              )}
              <div>
                <Label>Email</Label>
                <Input
                  type="email"
                  value={customerForm.email}
                  onChange={(e) => setCustomerForm({ ...customerForm, email: e.target.value })}
                  required
                  data-testid="customer-email-input"
                />
              </div>
              <div>
                <Label>Password</Label>
                <Input
                  type="password"
                  value={customerForm.password}
                  onChange={(e) => setCustomerForm({ ...customerForm, password: e.target.value })}
                  required
                  data-testid="customer-password-input"
                />
              </div>
              <Button
                type="submit"
                disabled={loading}
                className="w-full bg-primary hover:bg-primary/90"
                data-testid="customer-submit-button"
              >
                {loading ? 'Please wait...' : (isRegister ? 'Create Account' : 'Login')}
              </Button>
            </form>
          </TabsContent>

          <TabsContent value="business">
            <form onSubmit={handleBusinessSubmit} className="space-y-4">
              {isRegister && (
                <>
                  <div>
                    <Label>Owner Name</Label>
                    <Input
                      value={businessForm.owner_name}
                      onChange={(e) => setBusinessForm({ ...businessForm, owner_name: e.target.value })}
                      required
                      data-testid="business-owner-input"
                    />
                  </div>
                  <div>
                    <Label>Business Name</Label>
                    <Input
                      value={businessForm.business_name}
                      onChange={(e) => setBusinessForm({ ...businessForm, business_name: e.target.value })}
                      required
                      data-testid="business-name-input"
                    />
                  </div>
                  <div>
                    <Label>Business Type</Label>
                    <Input
                      value={businessForm.business_type}
                      onChange={(e) => setBusinessForm({ ...businessForm, business_type: e.target.value })}
                      placeholder="e.g., Retail, Gold Shop, Mall"
                      required
                      data-testid="business-type-input"
                    />
                  </div>
                  <div>
                    <Label>Phone Number (Optional)</Label>
                    <div className="flex gap-2">
                      <select
                        value={businessCountryCode}
                        onChange={(e) => setBusinessCountryCode(e.target.value)}
                        className="w-32 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
                        data-testid="business-country-code"
                      >
                        {countryCodes.map((country) => (
                          <option key={country.code} value={country.code}>
                            {country.flag} {country.code}
                          </option>
                        ))}
                      </select>
                      <Input
                        type="tel"
                        value={businessForm.phone_number}
                        onChange={(e) => setBusinessForm({ ...businessForm, phone_number: e.target.value.replace(/[^0-9]/g, '') })}
                        placeholder="1234567890"
                        data-testid="business-phone-input"
                        className="flex-1"
                      />
                    </div>
                  </div>
                </>
              )}
              <div>
                <Label>Email</Label>
                <Input
                  type="email"
                  value={businessForm.email}
                  onChange={(e) => setBusinessForm({ ...businessForm, email: e.target.value })}
                  required
                  data-testid="business-email-input"
                />
              </div>
              <div>
                <Label>Password</Label>
                <Input
                  type="password"
                  value={businessForm.password}
                  onChange={(e) => setBusinessForm({ ...businessForm, password: e.target.value })}
                  required
                  data-testid="business-password-input"
                />
              </div>
              <Button
                type="submit"
                disabled={loading}
                className="w-full bg-primary hover:bg-primary/90"
                data-testid="business-submit-button"
              >
                {loading ? 'Please wait...' : (isRegister ? 'Create Business Account' : 'Login')}
              </Button>
            </form>
          </TabsContent>

          {!isRegister && (
            <TabsContent value="admin">
              <form onSubmit={handleAdminSubmit} className="space-y-4">
                <div>
                  <Label>Admin Email</Label>
                  <Input
                    type="email"
                    value={adminForm.email}
                    onChange={(e) => setAdminForm({ ...adminForm, email: e.target.value })}
                    required
                    data-testid="admin-email-input"
                  />
                </div>
                <div>
                  <Label>Password</Label>
                  <Input
                    type="password"
                    value={adminForm.password}
                    onChange={(e) => setAdminForm({ ...adminForm, password: e.target.value })}
                    required
                    data-testid="admin-password-input"
                  />
                </div>
                <Button
                  type="submit"
                  disabled={loading}
                  className="w-full bg-primary hover:bg-primary/90"
                  data-testid="admin-submit-button"
                >
                  {loading ? 'Please wait...' : 'Login as Admin'}
                </Button>
              </form>
            </TabsContent>
          )}
        </Tabs>

        <p className="text-center mt-6 text-sm text-gray-600">
          {isRegister ? 'Already have an account?' : "Don't have an account?"}{' '}
          <button
            onClick={() => navigate(isRegister ? '/login' : '/register')}
            className="text-primary font-semibold hover:underline"
            data-testid="toggle-auth-link"
          >
            {isRegister ? 'Login' : 'Sign up'}
          </button>
        </p>
      </Card>
    </div>
  );
}