import { Image } from 'expo-image';
import { Platform, StyleSheet, TextInput, TouchableOpacity, Alert } from 'react-native';
import { useState } from 'react';

import { HelloWave } from '@/components/hello-wave';
import ParallaxScrollView from '@/components/parallax-scroll-view';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Link } from 'expo-router';
import { useAuth } from '@/hooks/useAuth';

export default function HomeScreen() {
  const { isAuthenticated, user, startGuestSession, loginWithPhone, verifyOtp, logout, isLoading } = useAuth();
  const [phone, setPhone] = useState('');
  const [otp, setOtp] = useState('');
  const [authToken, setAuthToken] = useState('');
  const [showOtpInput, setShowOtpInput] = useState(false);

  const handleGuestLogin = async () => {
    const deviceId = 'test-device-' + Date.now(); // In real app, use proper device ID
    const response = await startGuestSession(deviceId);
    if (response.error) {
      Alert.alert('Error', response.error);
    }
  };

  const handlePhoneLogin = async () => {
    if (!phone) {
      Alert.alert('Error', 'Please enter phone number');
      return;
    }
    const response = await loginWithPhone(phone);
    if (response.data) {
      setAuthToken(response.data.token);
      setShowOtpInput(true);
    } else {
      Alert.alert('Error', response.error || 'Failed to send OTP');
    }
  };

  const handleVerifyOtp = async () => {
    if (!otp) {
      Alert.alert('Error', 'Please enter OTP');
      return;
    }
    const response = await verifyOtp(phone, authToken, otp);
    if (response.error) {
      Alert.alert('Error', response.error);
    } else {
      setShowOtpInput(false);
      setPhone('');
      setOtp('');
      setAuthToken('');
    }
  };

  const handleLogout = async () => {
    await logout();
  };

  if (isLoading) {
    return (
      <ThemedView style={styles.center}>
        <ThemedText>Loading...</ThemedText>
      </ThemedView>
    );
  }

  return (
    <ParallaxScrollView
      headerBackgroundColor={{ light: '#A1CEDC', dark: '#1D3D47' }}
      headerImage={
        <Image
          source={require('@/assets/images/partial-react-logo.png')}
          style={styles.reactLogo}
        />
      }>
      <ThemedView style={styles.titleContainer}>
        <ThemedText type="title">Campus Eats</ThemedText>
        <HelloWave />
      </ThemedView>

      {isAuthenticated ? (
        <ThemedView style={styles.stepContainer}>
          <ThemedText type="subtitle">Welcome back!</ThemedText>
          <ThemedText>User ID: {user?.id}</ThemedText>
          <TouchableOpacity style={styles.button} onPress={handleLogout}>
            <ThemedText style={styles.buttonText}>Logout</ThemedText>
          </TouchableOpacity>
        </ThemedView>
      ) : (
        <>
          <ThemedView style={styles.stepContainer}>
            <ThemedText type="subtitle">Login as Guest</ThemedText>
            <TouchableOpacity style={styles.button} onPress={handleGuestLogin}>
              <ThemedText style={styles.buttonText}>Continue as Guest</ThemedText>
            </TouchableOpacity>
          </ThemedView>

          <ThemedView style={styles.stepContainer}>
            <ThemedText type="subtitle">Login with Phone</ThemedText>
            {!showOtpInput ? (
              <>
                <TextInput
                  style={styles.input}
                  placeholder="Enter phone number"
                  value={phone}
                  onChangeText={setPhone}
                  keyboardType="phone-pad"
                />
                <TouchableOpacity style={styles.button} onPress={handlePhoneLogin}>
                  <ThemedText style={styles.buttonText}>Send OTP</ThemedText>
                </TouchableOpacity>
              </>
            ) : (
              <>
                <TextInput
                  style={styles.input}
                  placeholder="Enter OTP"
                  value={otp}
                  onChangeText={setOtp}
                  keyboardType="numeric"
                />
                <TouchableOpacity style={styles.button} onPress={handleVerifyOtp}>
                  <ThemedText style={styles.buttonText}>Verify OTP</ThemedText>
                </TouchableOpacity>
              </>
            )}
          </ThemedView>
        </>
      )}

      <ThemedView style={styles.stepContainer}>
        <Link href="/modal">
          <Link.Trigger>
            <ThemedText type="subtitle">Explore App</ThemedText>
          </Link.Trigger>
          <Link.Preview />
          <Link.Menu>
            <Link.MenuAction title="Action" icon="cube" onPress={() => alert('Action pressed')} />
            <Link.MenuAction
              title="Share"
              icon="square.and.arrow.up"
              onPress={() => alert('Share pressed')}
            />
            <Link.Menu title="More" icon="ellipsis">
              <Link.MenuAction
                title="Delete"
                icon="trash"
                destructive
                onPress={() => alert('Delete pressed')}
              />
            </Link.Menu>
          </Link.Menu>
        </Link>

        <ThemedText>
          {`Tap the Explore tab to learn more about what's included in this starter app.`}
        </ThemedText>
      </ThemedView>
    </ParallaxScrollView>
  );
}

const styles = StyleSheet.create({
  titleContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  stepContainer: {
    gap: 8,
    marginBottom: 8,
  },
  reactLogo: {
    height: 178,
    width: 290,
    bottom: 0,
    left: 0,
    position: 'absolute',
  },
  button: {
    backgroundColor: '#007AFF',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
  },
  buttonText: {
    color: 'white',
    fontWeight: 'bold',
  },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    padding: 12,
    borderRadius: 8,
    marginBottom: 8,
  },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
