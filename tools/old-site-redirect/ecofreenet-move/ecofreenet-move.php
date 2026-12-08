<?php
/*
Plugin Name: 에코프리넷 새 주소로 이동
Description: 예전 사이트(nsysn.cafe24.com)의 주소를 https://ecofreenet.com 의 같은 분야 페이지로 영구 이동(301)합니다. 플러그인을 끄면 예전 사이트가 다시 보입니다. 관리자 화면과 로그인은 이동하지 않습니다.
Version: 1.0
*/

function ecofreenet_move_redirect() {
	if ( is_admin() || ( defined( 'DOING_AJAX' ) && DOING_AJAX ) || ( defined( 'DOING_CRON' ) && DOING_CRON ) ) {
		return;
	}
	$uri  = isset( $_SERVER['REQUEST_URI'] ) ? $_SERVER['REQUEST_URI'] : '/';
	$path = trim( rawurldecode( (string) parse_url( $uri, PHP_URL_PATH ) ), '/' );
	if ( preg_match( '#^(wp-login\.php|wp-admin|wp-content|wp-includes|wp-cron\.php|xmlrpc\.php)#', $path ) ) {
		return;
	}

	// 번호 주소 (?p=번호 · ?page_id=번호)
	$ids = array(
		'50'  => 'solutions/network.html', '407' => 'solutions/network.html', '488' => 'solutions/network.html',
		'330' => 'solutions/docs.html',    '433' => 'solutions/docs.html',    '448' => 'solutions/docs.html',
		'590' => 'solutions/dlp.html',     '592' => 'solutions/dlp.html',     '647' => 'solutions/dlp.html',
		'332' => 'solutions/storage.html',
		'405' => 'solutions/vdi.html',
		'575' => 'solutions/erp.html',
		'578' => 'solutions/groupware.html',
		'594' => 'solutions/mail.html',
		'679' => 'solutions/ips.html',
		'327' => 'solutions/software.html',
		'43'  => 'contact.html',
	);
	// 이름 주소
	$paths = array(
		'네트워크'                         => 'solutions/network.html',
		'project/5555'                     => 'solutions/network.html',
		'project/망-이중화'                => 'solutions/network.html',
		'문서중앙화'                       => 'solutions/docs.html',
		'project/문서중앙화'               => 'solutions/docs.html',
		'project/22'                       => 'solutions/docs.html',
		'project/보안usb'                  => 'solutions/dlp.html',
		'project/개인정보유출방지솔루션'   => 'solutions/dlp.html',
		'project/dlpdata-loss-prevention'  => 'solutions/dlp.html',
		'project/storage'                  => 'solutions/storage.html',
		'project/가상화-솔루션'            => 'solutions/vdi.html',
		'project/erp'                      => 'solutions/erp.html',
		'project/그룹웨어'                 => 'solutions/groupware.html',
		'project/메일보안솔루션'           => 'solutions/mail.html',
		'project/ips'                      => 'solutions/ips.html',
		'project/11'                       => 'solutions/software.html',
		'오시는길'                         => 'contact.html',
	);

	$to = '';  // 나머지(첫 페이지·메뉴·게시판·보관함)는 새 첫 페이지로
	$id = isset( $_GET['p'] ) ? $_GET['p'] : ( isset( $_GET['page_id'] ) ? $_GET['page_id'] : '' );
	if ( $id !== '' && isset( $ids[ $id ] ) ) {
		$to = $ids[ $id ];
	} elseif ( isset( $paths[ $path ] ) ) {
		$to = $paths[ $path ];
	}
	wp_redirect( 'https://ecofreenet.com/' . $to, 301 );
	exit;
}
add_action( 'init', 'ecofreenet_move_redirect', 1 );
