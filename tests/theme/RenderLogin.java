import freemarker.cache.*;
import freemarker.core.HTMLOutputFormat;
import freemarker.template.*;
import java.nio.file.*;
import java.util.*;
import java.io.*;

/** Render the actual custom theme against the pinned, unmodified Keycloak parent.
 * Synthetic identities only; this does not authenticate users or start Keycloak. */
public class RenderLogin {
  static TemplateMethodModelEx method(java.util.function.Function<List, Object> fn) { return args -> fn.apply(args); }
  public static void main(String[] args) throws Exception {
    Path theme=Path.of(args[0]), upstream=Path.of(args[1]), out=Path.of(args[2]);
    Files.createDirectories(out);
    Configuration cfg=new Configuration(Configuration.VERSION_2_3_34);
    cfg.setDefaultEncoding("UTF-8");
    cfg.setOutputFormat(HTMLOutputFormat.INSTANCE);
    cfg.setTemplateExceptionHandler(TemplateExceptionHandler.RETHROW_HANDLER);
    cfg.setTemplateLoader(new MultiTemplateLoader(new TemplateLoader[]{new FileTemplateLoader(theme.toFile()),new FileTemplateLoader(upstream.resolve("theme/keycloak.v2/login").toFile()),new FileTemplateLoader(upstream.resolve("theme/base/login").toFile())}));
    // The shared layout may change visual markup, but not upstream auth scripts.
    var scriptPattern=java.util.regex.Pattern.compile("<script\\b[\\s\\S]*?</script>");
    String parentLayout=Files.readString(upstream.resolve("theme/keycloak.v2/login/template.ftl"));
    String customLayout=Files.readString(theme.resolve("template.ftl"));
    var expectedScripts=scriptPattern.matcher(parentLayout).results().map(java.util.regex.MatchResult::group).toList();
    var actualScripts=scriptPattern.matcher(customLayout).results().map(java.util.regex.MatchResult::group).toList();
    if(!actualScripts.equals(expectedScripts))throw new AssertionError("Shared layout changed upstream authentication scripts");
    Properties props=new Properties(), messages=new Properties();
    for(Path p:List.of(upstream.resolve("theme/keycloak.v2/login/theme.properties"),theme.resolve("theme.properties")))try(var r=Files.newBufferedReader(p)){props.load(r);}
    for(Path p:List.of(upstream.resolve("theme/base/login/messages/messages_en.properties"),theme.resolve("messages/messages_en.properties")))try(var r=Files.newBufferedReader(p)){messages.load(r);}
    for(String variant:List.of("login","invalid","global-error","username-hidden","remember-me","email-only","no-password","reset","update-password","staff-setup","expired-link","verify-email","verify-email-action","setup-complete","error")) {
      boolean invalid=variant.equals("invalid");
      Map<String,Object> model=new HashMap<>();
      model.put("social",Map.of("providers",List.of()));model.put("passwordPolicies",Map.of());
      model.put("properties",props);model.put("lang","en");model.put("darkMode",true);model.put("pageId",variant);
      model.put("msg",method(a->{String text=messages.getProperty(a.get(0).toString(),a.get(0).toString());return text.replace("{0}",a.size()>1?a.get(1).toString():"ArenaOps");}));
      model.put("kcSanitize",method(a->a.get(0).toString()));
      model.put("realm",Map.of("password",!variant.equals("no-password"),"registrationAllowed",true,"loginWithEmailAllowed",true,"registrationEmailAsUsername",variant.equals("email-only"),"rememberMe",variant.equals("remember-me"),"resetPasswordAllowed",true,"internationalizationEnabled",false,"displayName","ArenaOps","duplicateEmailsAllowed",false));
      model.put("url",Map.of("resourcesPath","https://theme.test/resources","resourcesCommonPath","https://theme.test/common","loginAction","https://keycloak.test/auth/login-actions/authenticate?session_code=fixture&execution=fixture","loginResetCredentialsUrl","https://keycloak.test/auth/login-actions/reset-credentials","loginUrl","https://keycloak.test/auth/login","ssoLoginInOtherTabsUrl","https://keycloak.test/auth/check"));
      model.put("client",Map.of("baseUrl","https://sit.arenaops.in/"));model.put("login",Map.of("username",invalid?"wrong@example.test":""));
      model.put("auth",Map.of("showUsername",method(a->false),"showResetCredentials",method(a->false),"showTryAnotherWayLink",method(a->false),"selectedCredential","fixture-credential","attemptedUsername","invited@example.test"));
      model.put("messagesPerField",Map.of("existsError",method(a->invalid),"getFirstError",method(a->invalid?"Invalid username or password.":""),"get",method(a->invalid&&a.get(0).toString().equals("username")?"Invalid username or password.":"")));
      if(variant.equals("username-hidden"))model.put("usernameHidden",true);
      if(variant.equals("global-error"))model.put("message",Map.of("type","error","summary","Your account is disabled. Contact your academy owner."));
      String template="login.ftl";
      if(variant.startsWith("verify-email")) {
        template="login-verify-email.ftl";model.put("user",Map.of("email","invited@example.test"));model.put("verifyEmail","invited@example.test");
        if(variant.equals("verify-email-action"))model.put("isAppInitiatedAction",true);
      }
      if(variant.equals("setup-complete")) {template="info.ftl";model.put("message",Map.of("type","success","summary",messages.getProperty("accountUpdatedMessage")));}
      if(variant.equals("error")) {template="error.ftl";model.put("message",Map.of("type","error","summary","This action is no longer available. Return to ArenaOps to continue."));}
      if(variant.equals("reset"))template="login-reset-password.ftl";
      if(variant.equals("update-password"))template="login-update-password.ftl";
      if(variant.equals("staff-setup")||variant.equals("expired-link")) {
        template="info.ftl";model.put("message",Map.of("type","info","summary",variant.equals("expired-link")?messages.getProperty("expiredActionMessage"):"Continue account setup"));
        if(variant.equals("staff-setup")){model.put("requiredActions",List.of("ARENA_STAFF_SETUP","VERIFY_EMAIL","UPDATE_PASSWORD"));model.put("actionUri","https://keycloak.test/auth/login-actions/required-action?execution=fixture");}
      }
      try(Writer writer=Files.newBufferedWriter(out.resolve(variant+".html"))){cfg.getTemplate(template).process(model,writer);}
      System.out.println("Rendered "+variant);
    }
  }
}
