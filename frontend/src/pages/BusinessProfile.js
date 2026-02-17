import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import BusinessQRCode from '@/components/BusinessQRCode';
import axios from 'axios';
import { toast } from 'sonner';
import { 
  ArrowLeft, Building, User, Mail, MapPin, Briefcase, 
  Phone, Edit, Save, X, Facebook, Instagram, Linkedin, Youtube, AtSign 
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const COUNTRY_CODES = [
  { code: '+1', country: 'US', flag: '🇺🇸' },
  { code: '+44', country: 'UK', flag: '🇬🇧' },
  { code: '+91', country: 'IN', flag: '🇮🇳' },
  { code: '+86', country: 'CN', flag: '🇨🇳' },
  { code: '+81', country: 'JP', flag: '🇯🇵' },
  { code: '+82', country: 'KR', flag: '🇰🇷' },
  { code: '+49', country: 'DE', flag: '🇩🇪' },
  { code: '+33', country: 'FR', flag: '🇫🇷' },
  { code: '+39', country: 'IT', flag: '🇮🇹' },
  { code: '+34', country: 'ES', flag: '🇪🇸' },
  { code: '+61', country: 'AU', flag: '🇦🇺' },
  { code: '+55', country: 'BR', flag: '🇧🇷' },
  { code: '+52', country: 'MX', flag: '🇲🇽' },
  { code: '+7', country: 'RU', flag: '🇷🇺' },
  { code: '+27', country: 'ZA', flag: '🇿🇦' }
];

export default function BusinessProfile() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);
  const [isEditing, setIsEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editForm, setEditForm] = useState({
    business_address: '',
    phone_country_code: '+1',
    phone_number: '',
    support_email: '',
    facebook_url: '',
    instagram_url: '',
    linkedin_url: '',
    youtube_url: ''
  });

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
      
      // Initialize edit form with existing data
      const phone = response.data.phone_number || '';
      let countryCode = '+1';
      let phoneNum = phone;
      
      // Extract country code if phone exists
      if (phone) {
        const match = phone.match(/^(\+\d+)/);
        if (match) {
          countryCode = match[1];
          phoneNum = phone.replace(countryCode, '').trim();
        }
      }
      
      setEditForm({
        business_address: response.data.business_address || '',
        phone_country_code: countryCode,
        phone_number: phoneNum,
        support_email: response.data.support_email || '',
        facebook_url: response.data.facebook_url || '',
        instagram_url: response.data.instagram_url || '',
        linkedin_url: response.data.linkedin_url || '',
        youtube_url: response.data.youtube_url || ''
      });
    } catch (error) {
      console.error('Error fetching profile:', error);
      toast.error('Failed to load profile');
    }
  };

  const handleEdit = () => {
    setIsEditing(true);
  };

  const handleCancel = () => {
    setIsEditing(false);
    // Reset form to current profile data
    fetchProfile();
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const token = localStorage.getItem('token');
      
      // Combine country code and phone number
      const fullPhone = editForm.phone_number 
        ? `${editForm.phone_country_code}${editForm.phone_number}`
        : '';
      
      const updateData = {
        business_address: editForm.business_address,
        phone_number: fullPhone,
        support_email: editForm.support_email,
        facebook_url: editForm.facebook_url,
        instagram_url: editForm.instagram_url,
        linkedin_url: editForm.linkedin_url,
        youtube_url: editForm.youtube_url
      };
      
      await axios.put(`${API}/business/profile`, updateData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      toast.success('Profile updated successfully!');
      setIsEditing(false);
      fetchProfile();
    } catch (error) {
      console.error('Error updating profile:', error);
      toast.error(error.response?.data?.detail || 'Failed to update profile');
    } finally {
      setSaving(false);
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
    <div className="min-h-screen bg-cream pt-6 pb-12" data-testid="business-profile-page">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <Button
          onClick={() => navigate('/business/dashboard')}
          variant="ghost"
          className="mb-6"
          data-testid="back-button"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back
        </Button>

        <div className="flex justify-between items-center mb-8">
          <h1 className="font-playfair font-bold text-4xl text-primary">Business Profile</h1>
          {!isEditing ? (
            <Button onClick={handleEdit} className="bg-primary hover:bg-primary/90">
              <Edit className="w-4 h-4 mr-2" />
              Edit Profile
            </Button>
          ) : (
            <div className="flex gap-2">
              <Button onClick={handleCancel} variant="outline" disabled={saving}>
                <X className="w-4 h-4 mr-2" />
                Cancel
              </Button>
              <Button onClick={handleSave} className="bg-green-600 hover:bg-green-700" disabled={saving}>
                <Save className="w-4 h-4 mr-2" />
                {saving ? 'Saving...' : 'Save Changes'}
              </Button>
            </div>
          )}
        </div>

        <Card className="p-8">
          {/* Header */}
          <div className="flex items-center mb-8">
            <div className="w-20 h-20 bg-gradient-to-br from-amber-600 to-amber-500 rounded-full flex items-center justify-center mr-6">
              <Building className="w-10 h-10 text-white" />
            </div>
            <div>
              <h2 className="font-playfair font-bold text-3xl text-primary mb-1">{profile.business_name}</h2>
              <p className="font-outfit text-sm text-gray-500" data-testid="business-id">ID: {profile.business_id}</p>
            </div>
          </div>

          {/* Basic Info (Read-only) */}
          <div className="space-y-4 mb-6">
            <div className="flex items-start">
              <User className="w-5 h-5 text-amber-600 mr-4 mt-1" />
              <div>
                <p className="font-outfit text-sm text-gray-500">Owner Name</p>
                <p className="font-outfit text-lg text-gray-800" data-testid="owner-name">{profile.owner_name}</p>
              </div>
            </div>

            <div className="flex items-start">
              <Mail className="w-5 h-5 text-amber-600 mr-4 mt-1" />
              <div>
                <p className="font-outfit text-sm text-gray-500">Email</p>
                <p className="font-outfit text-lg text-gray-800" data-testid="email">{profile.email}</p>
              </div>
            </div>

            <div className="flex items-start">
              <Briefcase className="w-5 h-5 text-amber-600 mr-4 mt-1" />
              <div>
                <p className="font-outfit text-sm text-gray-500">Business Type</p>
                <p className="font-outfit text-lg text-gray-800" data-testid="business-type">{profile.business_type}</p>
              </div>
            </div>
          </div>

          {/* Editable Fields */}
          <div className="border-t pt-6">
            <h3 className="font-playfair font-bold text-xl text-primary mb-4">Contact & Social Information</h3>
            
            {isEditing ? (
              <div className="space-y-6">
                {/* Address */}
                <div>
                  <Label htmlFor="business-address" className="flex items-center gap-2 mb-2">
                    <MapPin className="w-4 h-4 text-amber-600" />
                    Business Address
                  </Label>
                  <Textarea
                    id="business-address"
                    value={editForm.business_address}
                    onChange={(e) => setEditForm({ ...editForm, business_address: e.target.value })}
                    placeholder="Enter your business address"
                    rows={3}
                  />
                </div>

                {/* Phone Number */}
                <div>
                  <Label htmlFor="phone-number" className="flex items-center gap-2 mb-2">
                    <Phone className="w-4 h-4 text-amber-600" />
                    Phone Number
                  </Label>
                  <div className="flex gap-2">
                    <Select
                      value={editForm.phone_country_code}
                      onValueChange={(value) => setEditForm({ ...editForm, phone_country_code: value })}
                    >
                      <SelectTrigger className="w-32">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {COUNTRY_CODES.map((country) => (
                          <SelectItem key={country.code} value={country.code}>
                            {country.flag} {country.code}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <Input
                      id="phone-number"
                      type="tel"
                      value={editForm.phone_number}
                      onChange={(e) => setEditForm({ ...editForm, phone_number: e.target.value })}
                      placeholder="1234567890"
                      className="flex-1"
                    />
                  </div>
                </div>

                {/* Support Email */}
                <div>
                  <Label htmlFor="support-email" className="flex items-center gap-2 mb-2">
                    <AtSign className="w-4 h-4 text-amber-600" />
                    Support Email
                  </Label>
                  <Input
                    id="support-email"
                    type="email"
                    value={editForm.support_email}
                    onChange={(e) => setEditForm({ ...editForm, support_email: e.target.value })}
                    placeholder="support@yourbusiness.com"
                  />
                </div>

                {/* Social Media Links */}
                <div className="border-t pt-6">
                  <h4 className="font-semibold text-gray-800 mb-4">Social & Online Presence</h4>
                  
                  <div className="space-y-4">
                    {/* Facebook */}
                    <div>
                      <Label htmlFor="facebook" className="flex items-center gap-2 mb-2">
                        <Facebook className="w-4 h-4 text-blue-600" />
                        Facebook
                      </Label>
                      <Input
                        id="facebook"
                        value={editForm.facebook_url}
                        onChange={(e) => setEditForm({ ...editForm, facebook_url: e.target.value })}
                        placeholder="https://facebook.com/yourbusiness"
                      />
                    </div>

                    {/* Instagram */}
                    <div>
                      <Label htmlFor="instagram" className="flex items-center gap-2 mb-2">
                        <Instagram className="w-4 h-4 text-pink-600" />
                        Instagram
                      </Label>
                      <Input
                        id="instagram"
                        value={editForm.instagram_url}
                        onChange={(e) => setEditForm({ ...editForm, instagram_url: e.target.value })}
                        placeholder="https://instagram.com/yourbusiness"
                      />
                    </div>

                    {/* LinkedIn */}
                    <div>
                      <Label htmlFor="linkedin" className="flex items-center gap-2 mb-2">
                        <Linkedin className="w-4 h-4 text-blue-700" />
                        LinkedIn
                      </Label>
                      <Input
                        id="linkedin"
                        value={editForm.linkedin_url}
                        onChange={(e) => setEditForm({ ...editForm, linkedin_url: e.target.value })}
                        placeholder="https://linkedin.com/company/yourbusiness"
                      />
                    </div>

                    {/* YouTube */}
                    <div>
                      <Label htmlFor="youtube" className="flex items-center gap-2 mb-2">
                        <Youtube className="w-4 h-4 text-red-600" />
                        YouTube
                      </Label>
                      <Input
                        id="youtube"
                        value={editForm.youtube_url}
                        onChange={(e) => setEditForm({ ...editForm, youtube_url: e.target.value })}
                        placeholder="https://youtube.com/@yourbusiness"
                      />
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Address Display */}
                {profile.business_address && (
                  <div className="flex items-start">
                    <MapPin className="w-5 h-5 text-amber-600 mr-4 mt-1" />
                    <div>
                      <p className="font-outfit text-sm text-gray-500">Business Address</p>
                      <p className="font-outfit text-lg text-gray-800">{profile.business_address}</p>
                    </div>
                  </div>
                )}

                {/* Phone Display */}
                {profile.phone_number && (
                  <div className="flex items-start">
                    <Phone className="w-5 h-5 text-amber-600 mr-4 mt-1" />
                    <div>
                      <p className="font-outfit text-sm text-gray-500">Phone Number</p>
                      <p className="font-outfit text-lg text-gray-800">{profile.phone_number}</p>
                    </div>
                  </div>
                )}

                {/* Support Email Display */}
                {profile.support_email && (
                  <div className="flex items-start">
                    <AtSign className="w-5 h-5 text-amber-600 mr-4 mt-1" />
                    <div>
                      <p className="font-outfit text-sm text-gray-500">Support Email</p>
                      <p className="font-outfit text-lg text-gray-800">{profile.support_email}</p>
                    </div>
                  </div>
                )}

                {/* Social Media Display */}
                {(profile.facebook_url || profile.instagram_url || profile.linkedin_url || profile.youtube_url) && (
                  <div className="border-t pt-4 mt-4">
                    <p className="font-outfit text-sm text-gray-500 mb-3">Social & Online Presence</p>
                    <div className="flex flex-wrap gap-3">
                      {profile.facebook_url && (
                        <a
                          href={profile.facebook_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-700 rounded-lg hover:bg-blue-100 transition"
                        >
                          <Facebook className="w-5 h-5" />
                          <span className="text-sm font-medium">Facebook</span>
                        </a>
                      )}
                      {profile.instagram_url && (
                        <a
                          href={profile.instagram_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-2 px-4 py-2 bg-pink-50 text-pink-700 rounded-lg hover:bg-pink-100 transition"
                        >
                          <Instagram className="w-5 h-5" />
                          <span className="text-sm font-medium">Instagram</span>
                        </a>
                      )}
                      {profile.linkedin_url && (
                        <a
                          href={profile.linkedin_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-900 rounded-lg hover:bg-blue-100 transition"
                        >
                          <Linkedin className="w-5 h-5" />
                          <span className="text-sm font-medium">LinkedIn</span>
                        </a>
                      )}
                      {profile.youtube_url && (
                        <a
                          href={profile.youtube_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-2 px-4 py-2 bg-red-50 text-red-700 rounded-lg hover:bg-red-100 transition"
                        >
                          <Youtube className="w-5 h-5" />
                          <span className="text-sm font-medium">YouTube</span>
                        </a>
                      )}
                    </div>
                  </div>
                )}

                {/* Empty State */}
                {!profile.business_address && !profile.phone_number && !profile.support_email && 
                 !profile.facebook_url && !profile.instagram_url && !profile.linkedin_url && !profile.youtube_url && (
                  <div className="bg-gray-50 border border-gray-200 rounded-lg p-6 text-center">
                    <p className="text-gray-600 mb-3">No contact or social information added yet</p>
                    <Button onClick={handleEdit} variant="outline" size="sm">
                      <Edit className="w-4 h-4 mr-2" />
                      Add Information
                    </Button>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="pt-4 mt-6 border-t">
            <p className="font-outfit text-xs text-gray-500">
              Member since: {new Date(profile.created_at).toLocaleDateString()}
            </p>
          </div>
        </Card>

        {/* QR Code Section */}
        <div className="mt-8">
          <BusinessQRCode />
        </div>
      </div>
    </div>
  );
}
