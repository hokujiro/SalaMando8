// Integración de los diálogos síncronos y atajos de edición de WebKit con AppKit.
#import <AppKit/AppKit.h>
#import <WebKit/WebKit.h>
#import <objc/runtime.h>
static void showAlert(id self,SEL sel,WKWebView *view,NSString *message,WKFrameInfo *frame,void (^reply)(void)){
    NSAlert *alert=[NSAlert new];
    alert.messageText=@"Sala de Mando";
    alert.informativeText=message;
    [alert addButtonWithTitle:@"Aceptar"];
    [alert runModal];
    reply();
}
static void confirm(id self,SEL sel,WKWebView *view,NSString *message,WKFrameInfo *frame,void (^reply)(BOOL)){
    NSAlert *alert=[NSAlert new];
    alert.messageText=@"Sala de Mando";
    alert.informativeText=message;
    [alert addButtonWithTitle:@"Aceptar"];
    [alert addButtonWithTitle:@"Cancelar"].keyEquivalent=@"\e";
    reply([alert runModal]==NSAlertFirstButtonReturn);
}
void sala_dialogs(void){
    Class cls=NSClassFromString(@"WryWebViewUIDelegate");
    class_addMethod(cls,@selector(webView:runJavaScriptAlertPanelWithMessage:initiatedByFrame:completionHandler:),(IMP)showAlert,"v@:@@@@?");
    class_addMethod(cls,@selector(webView:runJavaScriptConfirmPanelWithMessage:initiatedByFrame:completionHandler:),(IMP)confirm,"v@:@@@@?");
}
void sala_menus(void){
    NSMenu *bar=[NSMenu new];
    NSMenu *app=[[NSMenu alloc] initWithTitle:@"Sala"];
    [app addItemWithTitle:@"Ocultar Sala" action:@selector(hide:) keyEquivalent:@"h"];
    [app addItemWithTitle:@"Cerrar Sala" action:@selector(performClose:) keyEquivalent:@"q"];
    [bar addItemWithTitle:@"Sala" action:nil keyEquivalent:@""].submenu=app;
    NSMenu *edit=[[NSMenu alloc] initWithTitle:@"Edición"];
    [edit addItemWithTitle:@"Deshacer" action:@selector(undo:) keyEquivalent:@"z"];
    [edit addItemWithTitle:@"Rehacer" action:@selector(redo:) keyEquivalent:@"Z"];
    [edit addItemWithTitle:@"Cortar" action:@selector(cut:) keyEquivalent:@"x"];
    [edit addItemWithTitle:@"Copiar" action:@selector(copy:) keyEquivalent:@"c"];
    [edit addItemWithTitle:@"Pegar" action:@selector(paste:) keyEquivalent:@"v"];
    [edit addItemWithTitle:@"Seleccionar todo" action:@selector(selectAll:) keyEquivalent:@"a"];
    [bar addItemWithTitle:@"Edición" action:nil keyEquivalent:@""].submenu=edit;
    NSApp.mainMenu=bar;
}
