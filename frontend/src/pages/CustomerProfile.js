import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import axios from 'axios';
import { ArrowLeft, User, Mail, Phone, MapPin, Building } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function CustomerProfile() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setProfile(response.data);
    } catch (error) {
      console.error('Error fetching profile:', error);
    }
  };

  if (!profile) {
    return (
      <div className="min-h-screen bg-cream flex items-center justify-center">
        <p className="font-outfit text-gray-600">Loading...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-cream pt-6 pb-12" data-testid="customer-profile-page">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <Button
          onClick={() => navigate('/customer/events')}
          variant="ghost"
          className="mb-6"
          data-testid="back-button"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back
        </Button>

        <h1 className="font-playfair font-bold text-4xl text-primary mb-8">My Profile</h1>

        <Card className="p-8">
          <div className="flex items-center mb-8">
            <div className="w-20 h-20 bg-gradient-to-br from-primary to-emerald-600 rounded-full flex items-center justify-center mr-6">
              <User className="w-10 h-10 text-white" />
            </div>
            <div>
              <h2 className="font-playfair font-bold text-3xl text-primary mb-1">{profile.full_name}</h2>
              <p className="font-outfit text-sm text-gray-500" data-testid="user-id">ID: {profile.user_id}</p>
            </div>
          </div>

          <div className="space-y-4">
            <div className="flex items-start">
              <Mail className="w-5 h-5 text-amber-600 mr-4 mt-1" />
              <div>
                <p className="font-outfit text-sm text-gray-500">Email</p>
                <p className="font-outfit text-lg text-gray-800" data-testid="email">{profile.email}</p>
              </div>
            </div>

            <div className="flex items-start">
              <Phone className="w-5 h-5 text-amber-600 mr-4 mt-1" />
              <div>
                <p className="font-outfit text-sm text-gray-500">Phone Number</p>
                <p className="font-outfit text-lg text-gray-800" data-testid="phone">{profile.phone_number}</p>
              </div>
            </div>

            {profile.address && (
              <div className="flex items-start">
                <MapPin className="w-5 h-5 text-amber-600 mr-4 mt-1" />
                <div>
                  <p className="font-outfit text-sm text-gray-500">Address</p>
                  <p className="font-outfit text-lg text-gray-800">{profile.address}</p>
                </div>
              </div>
            )}

            <div className="pt-4 border-t">
              <p className="font-outfit text-xs text-gray-500">
                Member since: {new Date(profile.created_at).toLocaleDateString()}
              </p>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}