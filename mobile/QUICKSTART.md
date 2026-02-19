# DogtyDraw Mobile - Quick Start Guide

## 🎯 Getting Started in 3 Steps

### Step 1: Navigate to Mobile Directory
```bash
cd /app/mobile
```

### Step 2: Start Development Server
```bash
yarn start
```

### Step 3: Test on Your Device

**Option A: Expo Go App (Easiest)**
1. Install "Expo Go" from App Store (iOS) or Play Store (Android)
2. Scan the QR code shown in terminal
3. App will load on your phone

**Option B: iOS Simulator (Mac only)**
```bash
yarn ios
```

**Option C: Android Emulator**
```bash
yarn android
```

**Option D: Web Browser (for testing)**
```bash
yarn web
```

---

## 📱 Test the App

### Login Credentials

**Customer Account:**
- Create new account via registration screen
- OR use: `test_jb_1771352193@test.com / TestPass123!`

**Business Account:**
- Email: `biztest_1771350637@test.com`
- Password: `TestPass123!`

**Admin Account:**
- Email: `admin@dogtydraw.com`
- Password: `ThisIsAC0mplex&SecureP@sswordF0rDogtyDraw!`

---

## 🧪 Test Flows

### Customer Flow:
1. Register as customer → Auto-login
2. Browse events in "Discover" tab
3. Join an event → See "Pending Approval" status
4. Check "My Businesses" tab → See joined businesses
5. Check "My Events" tab → See joined events

### Business Flow:
1. Login as business → Dashboard shows
2. View "Dashboard" tab → See event statistics
3. View "Profile" tab → See business information

### Admin Flow:
1. Login as admin → Dashboard shows
2. View statistics
3. Note: Full features available on web version

---

## 🔧 Troubleshooting

### Cannot connect to backend
- Check `/app/mobile/.env` has correct `EXPO_PUBLIC_API_URL`
- Default: `https://dogtydraw.stage-preview.emergentagent.com/api`
- Backend must be running and accessible

### App crashes on startup
```bash
# Clear cache and restart
cd /app/mobile
rm -rf node_modules
yarn install
yarn start --clear
```

### Dependencies issues
```bash
# Reinstall dependencies
cd /app/mobile
yarn install
```

---

## 🚀 Building for Production

### Android APK (Development Build)
```bash
expo build:android -t apk
```

### iOS IPA (Requires Mac + Apple Developer Account)
```bash
expo build:ios
```

### Using EAS Build (Recommended)
```bash
# Install EAS CLI
npm install -g eas-cli

# Configure project
eas build:configure

# Build for Android
eas build --platform android

# Build for iOS  
eas build --platform ios

# Build for both
eas build --platform all
```

---

## 📦 Deployment to Stores

### Google Play Store
1. Build Android APK/AAB with EAS
2. Create developer account ($25 one-time)
3. Upload to Play Console
4. Fill in store listing
5. Submit for review

### Apple App Store
1. Build iOS IPA with EAS (requires Mac + $99/year account)
2. Create app in App Store Connect
3. Upload via Transporter or Xcode
4. Fill in app information
5. Submit for review

---

## 🔄 Updates

### Over-the-Air (OTA) Updates
```bash
expo publish
```
Users will receive updates automatically without app store submission (for JS changes only).

---

## ⚙️ Configuration

### Update Backend URL
Edit `/app/mobile/.env`:
```
EXPO_PUBLIC_API_URL=https://your-production-backend.com/api
```

### Update App Name/Icon
Edit `/app/mobile/app.json`:
- `name`: App display name
- `icon`: Path to app icon (1024x1024 PNG)
- `splash`: Path to splash screen

---

## 🎨 Customization

### Colors
Edit `/app/mobile/src/constants/config.js`:
```javascript
export const COLORS = {
  primary: '#8B4513',    // Main brand color
  secondary: '#D2691E',  // Accent color
  success: '#22c55e',    // Success states
  // ... more colors
};
```

---

## 📊 Features Comparison

| Feature | Web | Mobile |
|---------|-----|--------|
| Customer: Browse Events | ✅ | ✅ |
| Customer: Join Events | ✅ | ✅ |
| Customer: Submit Receipts | ✅ | 🚧 |
| Customer: QR Scan | ✅ | 🚧 |
| Business: Dashboard | ✅ | ✅ |
| Business: Create Events | ✅ | 🚧 |
| Business: Approve Receipts | ✅ | 🚧 |
| Business: QR Code Gen | ✅ | 🚧 |
| Admin: Full Dashboard | ✅ | 📱 Basic |

✅ = Implemented | 🚧 = Future | 📱 = Limited

---

## 🎯 Next Steps

1. Test on real devices via Expo Go
2. Add camera integration for receipts
3. Implement QR code scanning
4. Add push notifications
5. Build and deploy to app stores

---

## 🆘 Need Help?

- **Expo Docs**: https://docs.expo.dev
- **React Navigation**: https://reactnavigation.org
- **Backend API**: Check web app documentation

---

**🎉 Your mobile app is ready to test!**

Run `cd /app/mobile && yarn start` to begin!
