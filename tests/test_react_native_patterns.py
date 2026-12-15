import dataclasses

import pytest

from capri_runtime.react_native_patterns import (
    AREA_NAVIGATION, AREA_STATE, AREA_DATA, AREA_LISTS,
    AREA_STYLING, AREA_NATIVE, AREA_SECURE, AREA_FORMS,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    ReactNativeReview, review_reactnative_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_NAVIGATION, AREA_STATE, AREA_DATA, AREA_LISTS,
            AREA_STYLING, AREA_NATIVE, AREA_SECURE, AREA_FORMS,
        }

    def test_navigation(self):
        assert classify_pattern_area("navigation expo router route route params deep link router app/") == AREA_NAVIGATION

    def test_state(self):
        assert classify_pattern_area("state state separation client store server state zustand jotai context store") == AREA_STATE

    def test_data(self):
        assert classify_pattern_area("data fetching tanstack query usequery usemutation zod api server cache") == AREA_DATA

    def test_lists(self):
        assert classify_pattern_area("list flatlist flashlist virtualize renderitem scrollview") == AREA_LISTS

    def test_styling(self):
        assert classify_pattern_area("styling stylesheet nativewind className style utility class") == AREA_STYLING

    def test_native(self):
        assert classify_pattern_area("native api expo-location expo-camera useeffect subscription native module") == AREA_NATIVE

    def test_secure(self):
        assert classify_pattern_area("secure storage secure-store expo-secure-store asyncstorage token storage keychain") == AREA_SECURE

    def test_forms(self):
        assert classify_pattern_area("form react hook form useform zod resolver form state controller") == AREA_FORMS

    def test_default_navigation(self):
        assert classify_pattern_area("some unrelated topic") == AREA_NAVIGATION


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_navigation_idiom(self):
        assert "Zod" in select_idiom(AREA_NAVIGATION)

    def test_secure_idiom(self):
        assert "expo-secure-store" in select_idiom(AREA_SECURE)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_NAVIGATION]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "unvirtualized_list", "server_state_in_client_store",
            "token_in_asyncstorage", "unvalidated_route_params",
            "inline_style_hot_path", "secret_in_bundle",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "const Params = z.object({ id: z.string().uuid() })\n"
            "export default function UserRoute() {\n"
            "  const parsed = Params.safeParse(useLocalSearchParams())\n"
            "  if (!parsed.success) { router.replace('/not-found'); return null }\n"
            "  return <UserProfile userId={parsed.data.id} />\n"
            "}\n"
            "export function useUser(id: string) {\n"
            "  return useQuery({ queryKey: ['user', id], queryFn: async () => User.parse(await api.getUser(id)) })\n"
            "}\n"
            "<FlatList data={items} keyExtractor={(i) => i.id} renderItem={renderItem} initialNumToRender={10} />\n"
            "const styles = StyleSheet.create({ card: { padding: 16, borderRadius: 16 } })\n"
            "<View style={styles.card}><Text>Hello</Text></View>\n"
            "await SecureStore.setItemAsync('auth_token', token)\n"
            "const { control, handleSubmit } = useForm({ resolver: zodResolver(Schema) })\n"
        )
        assert detect_anti_pattern(code) == []

    def test_unvirtualized_list(self):
        code = "<ScrollView>{items.map((i) => <Row key={i.id} item={i} />)}</ScrollView>"
        assert "unvirtualized_list" in detect_anti_pattern(code)

    def test_flatlist_not_flagged(self):
        code = "<FlatList data={items} keyExtractor={(i) => i.id} renderItem={renderItem} />"
        assert "unvirtualized_list" not in detect_anti_pattern(code)

    def test_server_state_in_client_store(self):
        code = (
            "const useStore = create((set) => ({ users: [], setUsers: (u) => set({ users: u }) }))\n"
            "useEffect(() => { getUsers().then(setUsers) }, [])"
        )
        assert "server_state_in_client_store" in detect_anti_pattern(code)

    def test_usequery_not_flagged(self):
        code = "return useQuery({ queryKey: ['users'], queryFn: () => api.getUsers() })"
        assert "server_state_in_client_store" not in detect_anti_pattern(code)

    def test_token_in_asyncstorage(self):
        code = "await AsyncStorage.setItem('auth_token', token)"
        assert "token_in_asyncstorage" in detect_anti_pattern(code)

    def test_secure_store_not_flagged(self):
        code = "await SecureStore.setItemAsync('auth_token', token)"
        assert "token_in_asyncstorage" not in detect_anti_pattern(code)

    def test_unvalidated_route_params(self):
        code = "const { id } = useLocalSearchParams(); fetchUser(id)"
        assert "unvalidated_route_params" in detect_anti_pattern(code)

    def test_validated_route_params_not_flagged(self):
        code = "const parsed = Params.safeParse(useLocalSearchParams())\nif (!parsed.success) { router.replace('/not-found') }"
        assert "unvalidated_route_params" not in detect_anti_pattern(code)

    def test_inline_style_hot_path(self):
        code = "<View style={{ padding: 16, backgroundColor: '#fff' }} />"
        assert "inline_style_hot_path" in detect_anti_pattern(code)

    def test_stylesheet_not_flagged(self):
        code = "const styles = StyleSheet.create({ card: { padding: 16 } })\n<View style={styles.card} />"
        assert "inline_style_hot_path" not in detect_anti_pattern(code)

    def test_secret_in_bundle(self):
        code = "const STRIPE_SECRET = 'not_a_real_stripe_secret_value_12345'"
        assert "secret_in_bundle" in detect_anti_pattern(code)

    def test_no_secret_not_flagged(self):
        code = "const PUBLIC_KEY = 'public_key_value_not_real_12345'"
        assert "secret_in_bundle" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "<ScrollView>{items.map((i) => <Row key={i.id} item={i} />)}</ScrollView>\n"
            "await AsyncStorage.setItem('auth_token', token)\n"
            "const { id } = useLocalSearchParams(); fetchUser(id)\n"
            "const STRIPE_SECRET = 'not_a_real_stripe_secret_value_12345'\n"
        )
        review = review_reactnative_code(code)
        assert "unvirtualized_list" in review.anti_patterns
        assert "token_in_asyncstorage" in review.anti_patterns
        assert "unvalidated_route_params" in review.anti_patterns
        assert "secret_in_bundle" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "const parsed = Params.safeParse(useLocalSearchParams())\n"
            "return useQuery({ queryKey: ['user', id], queryFn: async () => User.parse(await api.getUser(id)) })\n"
            "<FlatList data={items} keyExtractor={(i) => i.id} renderItem={renderItem} />\n"
            "await SecureStore.setItemAsync('auth_token', token)\n"
        )
        review = review_reactnative_code(code)
        assert review.area == AREA_DATA
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_reactnative_code("<View />")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_reactnative_code("list flatlist flashlist virtualize renderitem scrollview")
        assert review.area == AREA_LISTS
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = ReactNativeReview(
            area=AREA_SECURE,
            anti_patterns=("token_in_asyncstorage",),
            idiom="Store tokens in expo-secure-store",
        )
        text = format_review(review)
        assert "React Native Pattern Review" in text
        assert "secure_storage" in text
        assert "token_in_asyncstorage" in text
        assert "expo-secure-store" in text

    def test_format_review_no_anti_patterns(self):
        review = ReactNativeReview(area=AREA_STYLING, anti_patterns=(), idiom="pick one styling system")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_react_native_patterns_navigation_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_navigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_navigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_state_separation_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_state_separation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_state_separation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_data_fetching_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_data_fetching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_data_fetching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_lists_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_lists_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_lists_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_styling_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_styling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_styling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_native_apis_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_native_apis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_native_apis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_secure_storage_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_secure_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_secure_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_forms_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_forms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_forms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_anti_unvirtualized_list_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_anti_unvirtualized_list_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_anti_unvirtualized_list_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_anti_server_state_in_client_store_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_anti_server_state_in_client_store_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_anti_server_state_in_client_store_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_anti_token_in_asyncstorage_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_anti_token_in_asyncstorage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_anti_token_in_asyncstorage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_anti_unvalidated_route_params_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_anti_unvalidated_route_params_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_anti_unvalidated_route_params_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_anti_inline_style_hot_path_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_anti_inline_style_hot_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_anti_inline_style_hot_path_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_native_patterns_anti_secret_in_bundle_decision():
    import capri_runtime.react_native_patterns as m
    r1 = m.react_native_patterns_anti_secret_in_bundle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_native_patterns_anti_secret_in_bundle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
